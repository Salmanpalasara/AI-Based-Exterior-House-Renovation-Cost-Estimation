import base64
from io import BytesIO
from pathlib import Path
import time
import cv2
import httpx
import numpy as np
from PIL import Image
from sqlalchemy.orm import Session

from app.config import settings
from app.models.assignment import MaterialAssignment
from app.models.estimate import RedesignVersion
from app.models.material import Material
from app.models.project import Project
from app.models.region import Region
from app.services.segmentation_service import get_ai_capabilities
from app.utils.image_utils import hex_to_rgb, load_image_rgb, make_seamless_tile
from app.utils.mask_utils import feather_mask, load_mask, rasterize_polygon_mask


def _resolve_disk_path(url_path: str | None) -> Path | None:
    if not url_path:
        return None
    name = Path(url_path).name
    if "/uploads/" in url_path:
        return settings.UPLOAD_DIR / name
    if "/masks/" in url_path:
        return settings.MASKS_DIR / name
    if "/textures/" in url_path:
        return settings.TEXTURES_DIR / name
    if "/previews/" in url_path:
        return settings.PREVIEWS_DIR / name
    p = Path(url_path)
    return p if p.exists() else None


def _build_region_mask(region: Region, width: int, height: int) -> np.ndarray:
    mask_disk = _resolve_disk_path(region.mask_path)
    if mask_disk and mask_disk.exists():
        return load_mask(mask_disk, width, height)
    return rasterize_polygon_mask(region.polygon_coordinates, width, height)


def _apply_material_to_roi(
    orig_rgb: np.ndarray,
    alpha_mask: np.ndarray,
    material: Material,
    blend_strength: float = 0.72,
) -> np.ndarray:
    """Luminance-preserving mask-based material blend keeping shadows & lighting intact."""
    h, w = orig_rgb.shape[:2]
    cat = (material.category or "").lower()
    base_rgb = np.array(hex_to_rgb(material.color_hex or "#E8DFD1"), dtype=np.float32)

    orig_f = orig_rgb.astype(np.float32)

    # Extract normalized luminance map from original image so sunlight/shadows stay realistic
    gray = cv2.cvtColor(orig_rgb, cv2.COLOR_RGB2GRAY).astype(np.float32) / 255.0
    local_mean = float(np.median(gray[alpha_mask > 0.2])) if np.any(alpha_mask > 0.2) else 0.5
    local_mean = max(local_mean, 0.22)
    rel_lum = np.clip(gray / local_mean, 0.48, 1.38)[:, :, None]

    # Load texture if available
    tex_path = _resolve_disk_path(material.texture_path)
    tiled_tex = None
    if tex_path and tex_path.exists():
        tex_rgb = load_image_rgb(tex_path)
        # Scale tile reasonably for exterior facade photo size while keeping aspect ratio
        if "stone" in cat or "tile" in cat:
            tile_sz = max(72, min(156, int(min(h, w) * 0.14)))
        elif "panel" in cat:
            tile_sz = max(84, min(168, int(min(h, w) * 0.16)))
        elif "metal" in cat or "glass" in cat:
            tile_sz = max(90, min(170, int(min(h, w) * 0.18)))
        else:
            tile_sz = max(96, min(192, int(min(h, w) * 0.20)))
        th, tw = tex_rgb.shape[:2]
        scale = tile_sz / max(th, tw, 1)
        new_w = max(32, int(round(tw * scale)))
        new_h = max(32, int(round(th * scale)))
        tex_resized = cv2.resize(tex_rgb, (new_w, new_h), interpolation=cv2.INTER_AREA)
        tiled_tex = make_seamless_tile(tex_resized, h, w).astype(np.float32)

    if "paint" in cat:
        # Preserve original L channel shading while shifting chromaticity cleanly;
        # if material is image-only (no color_hex), tile the uploaded image instead.
        if not material.color_hex and tiled_tex is not None:
            target_rgb = tiled_tex
        else:
            target_rgb = np.full_like(orig_f, base_rgb)
        shaded_target = np.clip(target_rgb * (rel_lum * 0.92 + 0.08), 0, 255)
        effective_alpha = alpha_mask * min(0.86, blend_strength + 0.08)
        blended = orig_f * (1.0 - effective_alpha[:, :, None]) + shaded_target * effective_alpha[:, :, None]

    elif "glass" in cat:
        # Semi-transparent architectural glass tint with specular highlight bands
        glass_layer = tiled_tex if tiled_tex is not None else np.full_like(orig_f, base_rgb)
        shaded_glass = np.clip(glass_layer * (rel_lum * 0.72 + 0.28), 0, 255)
        effective_alpha = alpha_mask * min(0.62, blend_strength * 0.80)
        blended = orig_f * (1.0 - effective_alpha[:, :, None]) + shaded_glass * effective_alpha[:, :, None]

    elif "metal" in cat:
        # Only darken/draw the metal bars while leaving background partially visible
        tex_layer = tiled_tex if tiled_tex is not None else np.full_like(orig_f, base_rgb)
        bar_mask = (np.mean(tex_layer, axis=2) < 165).astype(np.float32)
        bar_alpha = alpha_mask * bar_mask * min(0.92, blend_strength + 0.15)
        blended = orig_f * (1.0 - bar_alpha[:, :, None]) + tex_layer * bar_alpha[:, :, None]

    else:
        # Stone cladding, exterior tiles, texture finish, decorative panels
        tex_layer = tiled_tex if tiled_tex is not None else np.full_like(orig_f, base_rgb)
        shaded_tex = np.clip(tex_layer * (rel_lum * 0.86 + 0.14), 0, 255)
        strength = 0.84 if ("stone" in cat or "tile" in cat or "panel" in cat) else 0.76
        effective_alpha = alpha_mask * min(strength, blend_strength + 0.08)
        blended = orig_f * (1.0 - effective_alpha[:, :, None]) + shaded_tex * effective_alpha[:, :, None]

    return np.clip(blended, 0, 255).astype(np.uint8)


def build_ai_redesign_prompt(
    assignments: list[tuple[MaterialAssignment, Region, Material]],
    custom_prompt: str | None = None,
) -> str:
    if custom_prompt and custom_prompt.strip():
        return custom_prompt.strip()
    parts = []
    for _asgn, reg, mat in assignments:
        parts.append(f"{mat.material_name} ({mat.category}) on the {reg.label.lower()}")
    desc = ", ".join(parts) if parts else "modern weatherproof exterior paint on the main walls"
    return (
        f"Redesign the exterior of this residential house using {desc}. "
        "Preserve the exact original building structure, number of floors, window positions, "
        "balcony geometry, pillars, parapet wall, roof edges, entrance door, and camera perspective. "
        "Do not add or remove architectural elements. Realistic daylight architectural photography."
    )


def generate_mask_overlay_redesign(
    db: Session,
    project: Project,
    design_version: int = 1,
    blend_strength: float = 0.72,
) -> RedesignVersion:
    orig_path = _resolve_disk_path(project.original_image_path)
    if not orig_path or not orig_path.exists():
        raise ValueError("Original house photograph is missing. Please upload an image first.")

    rows = (
        db.query(MaterialAssignment, Region, Material)
        .join(Region, MaterialAssignment.region_id == Region.id)
        .join(Material, MaterialAssignment.material_id == Material.id)
        .filter(
            MaterialAssignment.project_id == project.id,
            MaterialAssignment.design_version == design_version,
        )
        .order_by(Region.id.asc())
        .all()
    )
    if not rows:
        raise ValueError(
            f"No materials are assigned for Design {design_version}. Please assign materials to at least one region."
        )

    orig_rgb = load_image_rgb(orig_path)
    h, w = orig_rgb.shape[:2]
    result = orig_rgb.copy()

    # Keep track of opening regions (windows/doors) so paint on a parent wall doesn't tint them
    openings = (
        db.query(Region)
        .filter(
            Region.project_id == project.id,
            Region.region_type.in_(["window", "door"]),
        )
        .all()
    )
    opening_union = np.zeros((h, w), dtype=np.uint8)
    for op in openings:
        opening_union = np.maximum(opening_union, _build_region_mask(op, w, h))

    # Paint larger background walls first, then foreground elements (pillars, railings, panels)
    priority = {
        "main_wall": 1,
        "parapet_wall": 2,
        "roof_edge": 2,
        "balcony_wall": 3,
        "decorative_panel": 4,
        "pillar": 5,
        "gate": 5,
        "railing": 6,
        "window": 7,
        "door": 7,
        "other": 3,
    }
    rows_sorted = sorted(rows, key=lambda item: priority.get(item[1].region_type, 3))

    design_name = rows_sorted[0][0].design_name or f"Design {design_version}"

    for _asgn, region, material in rows_sorted:
        raw_mask = _build_region_mask(region, w, h)
        # Do not overwrite windows/doors when coating a main wall
        if region.region_type in ("main_wall", "balcony_wall", "parapet_wall"):
            raw_mask = np.where(opening_union > 127, 0, raw_mask).astype(np.uint8)
        alpha = feather_mask(raw_mask, radius=4)
        result = _apply_material_to_roi(result, alpha, material, blend_strength=blend_strength)

    filename = f"project_{project.id}_design_{design_version}_{int(time.time())}.jpg"
    out_path = settings.PREVIEWS_DIR / filename
    Image.fromarray(result, mode="RGB").save(out_path, format="JPEG", quality=92)
    rel_url = f"/files/previews/{filename}"

    prompt_preview = build_ai_redesign_prompt(rows_sorted)
    redesign = RedesignVersion(
        project_id=project.id,
        design_version=design_version,
        design_name=design_name,
        method="mask_overlay",
        image_path=rel_url,
        prompt_used=prompt_preview,
        is_visual_approximation=True,
        status="completed",
        notes=(
            "Mask-based material overlay generated with OpenCV/Pillow using luminance-preserving blending. "
            "Pixels outside assigned regions remain unchanged. Visual approximation only."
        ),
    )
    db.add(redesign)
    project.redesigned_image_path = rel_url
    project.active_design_version = design_version
    project.project_status = "preview_generated"
    db.commit()
    db.refresh(redesign)
    return redesign


def generate_ai_inpainting_redesign(
    db: Session,
    project: Project,
    design_version: int = 1,
    custom_prompt: str | None = None,
) -> dict:
    """Optional external AI inpainting integration (OpenAI / Replicate). Never fakes results."""
    caps = get_ai_capabilities()
    rows = (
        db.query(MaterialAssignment, Region, Material)
        .join(Region, MaterialAssignment.region_id == Region.id)
        .join(Material, MaterialAssignment.material_id == Material.id)
        .filter(
            MaterialAssignment.project_id == project.id,
            MaterialAssignment.design_version == design_version,
        )
        .all()
    )
    if not rows:
        raise ValueError("Assign materials to at least one region before generating an AI preview.")

    prompt = build_ai_redesign_prompt(rows, custom_prompt)
    if not caps["ai_inpainting_available"]:
        return {
            "status": "unavailable",
            "provider": caps["ai_inpainting_provider"],
            "message": (
                f"AI image-to-image generation is not configured ({caps['ai_inpainting_status']}). "
                "No fake image was generated. Set AI_IMAGE_PROVIDER and the corresponding API key in backend/.env "
                "to enable external AI inpainting, or use the working Mask-Based Material Overlay preview."
            ),
            "prompt_used": prompt,
            "redesign": None,
        }

    orig_path = _resolve_disk_path(project.original_image_path)
    if not orig_path or not orig_path.exists():
        raise ValueError("Original house photograph is missing.")

    orig_rgb = load_image_rgb(orig_path)
    h, w = orig_rgb.shape[:2]

    combined_mask = np.zeros((h, w), dtype=np.uint8)
    for _asgn, region, _mat in rows:
        combined_mask = np.maximum(combined_mask, _build_region_mask(region, w, h))

    # Gemini native image editing / inpainting integration
    if caps["ai_inpainting_provider"] == "gemini":
        model_name = (settings.GEMINI_IMAGE_MODEL or "gemini-nano-banana-3").strip()
        endpoint = (
            f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent"
        )
        fallback_note = (
            "You can continue using the manual mask-based design overlay instead."
        )
        try:
            # Cap payload resolution reasonably to keep request fast and reliable
            max_side = 1280
            scale = min(1.0, max_side / float(max(w, h)))
            send_w, send_h = max(1, int(round(w * scale))), max(1, int(round(h * scale)))
            orig_send = Image.fromarray(orig_rgb).resize((send_w, send_h), Image.Resampling.LANCZOS)
            mask_send = Image.fromarray(combined_mask).resize((send_w, send_h), Image.Resampling.NEAREST)

            orig_buf, mask_buf = BytesIO(), BytesIO()
            orig_send.save(orig_buf, format="PNG")
            mask_send.convert("RGB").save(mask_buf, format="PNG")

            mask_prompt = (
                f"{prompt} "
                "The first image is the original house photograph. "
                "The second image is a black-and-white mask where WHITE areas indicate the exact "
                "regions to renovate and BLACK areas must remain completely unchanged. "
                "Return only the edited photorealistic house image preserving exact perspective and framing."
            )

            body = {
                "contents": [
                    {
                        "parts": [
                            {"text": mask_prompt},
                            {
                                "inlineData": {
                                    "mimeType": "image/png",
                                    "data": base64.b64encode(orig_buf.getvalue()).decode("ascii"),
                                }
                            },
                            {
                                "inlineData": {
                                    "mimeType": "image/png",
                                    "data": base64.b64encode(mask_buf.getvalue()).decode("ascii"),
                                }
                            },
                        ]
                    }
                ],
                "generationConfig": {
                    "responseModalities": ["TEXT", "IMAGE"],
                },
            }

            with httpx.Client(timeout=90.0) as client:
                resp = client.post(
                    endpoint,
                    headers={
                        "x-goog-api-key": settings.GEMINI_API_KEY,
                        "Content-Type": "application/json",
                    },
                    json=body,
                )

            if resp.status_code == 429:
                return {
                    "status": "error",
                    "provider": "gemini",
                    "message": (
                        "AI image could not be generated because your Gemini API quota or rate limit "
                        f"was reached (HTTP 429). {fallback_note}"
                    ),
                    "prompt_used": prompt,
                    "redesign": None,
                }
            if resp.status_code in (401, 403):
                return {
                    "status": "error",
                    "provider": "gemini",
                    "message": (
                        "AI image could not be generated — please verify your GEMINI_API_KEY is valid "
                        f"and billing/image access is enabled (HTTP {resp.status_code}). {fallback_note}"
                    ),
                    "prompt_used": prompt,
                    "redesign": None,
                }
            if resp.status_code == 404:
                return {
                    "status": "error",
                    "provider": "gemini",
                    "message": (
                        f"AI image could not be generated because Gemini model '{model_name}' was not found "
                        f"(HTTP 404). Update GEMINI_IMAGE_MODEL in backend/.env. {fallback_note}"
                    ),
                    "prompt_used": prompt,
                    "redesign": None,
                }
            if resp.status_code != 200:
                detail = ""
                try:
                    detail = resp.json().get("error", {}).get("message", "")
                except Exception:
                    detail = resp.text[:220]
                return {
                    "status": "error",
                    "provider": "gemini",
                    "message": (
                        f"AI image could not be generated (Gemini HTTP {resp.status_code})"
                        f"{f': {detail}' if detail else ''}. {fallback_note}"
                    ),
                    "prompt_used": prompt,
                    "redesign": None,
                }

            data = resp.json()
            candidates = data.get("candidates") or []
            img_b64 = None
            text_notes = []
            for cand in candidates:
                parts = (cand.get("content") or {}).get("parts") or []
                for part in parts:
                    inline = part.get("inlineData") or part.get("inline_data")
                    if inline and inline.get("data"):
                        img_b64 = inline["data"]
                        break
                    if part.get("text"):
                        text_notes.append(part["text"].strip())
                if img_b64:
                    break

            if not img_b64:
                reason = f" Response: {' '.join(text_notes)[:200]}" if text_notes else ""
                return {
                    "status": "error",
                    "provider": "gemini",
                    "message": (
                        f"AI image could not be generated — Gemini did not return an image.{reason} "
                        f"{fallback_note}"
                    ),
                    "prompt_used": prompt,
                    "redesign": None,
                }

            gen_img = Image.open(BytesIO(base64.b64decode(img_b64))).convert("RGB")
            gen_img = gen_img.resize((w, h), Image.Resampling.LANCZOS)
            gen_arr = np.array(gen_img, dtype=np.float32)

            # Composite strictly inside the saved region mask so unmasked house pixels stay untouched
            alpha = feather_mask(combined_mask, radius=4)[:, :, None]
            composited = np.clip(orig_rgb.astype(np.float32) * (1.0 - alpha) + gen_arr * alpha, 0, 255).astype(
                np.uint8
            )

            filename = f"project_{project.id}_gemini_d{design_version}_{int(time.time())}.jpg"
            out_path = settings.PREVIEWS_DIR / filename
            Image.fromarray(composited, mode="RGB").save(out_path, format="JPEG", quality=92)
            rel_url = f"/files/previews/{filename}"

            redesign = RedesignVersion(
                project_id=project.id,
                design_version=design_version,
                design_name=rows[0][0].design_name or f"Design {design_version}",
                method="ai_inpainting",
                image_path=rel_url,
                prompt_used=prompt,
                is_visual_approximation=True,
                status="completed",
                notes=(
                    f"AI-generated conceptual preview via Gemini ({model_name}), "
                    "composited strictly within selected region masks. Not construction-ready."
                ),
            )
            db.add(redesign)
            project.redesigned_image_path = rel_url
            db.commit()
            db.refresh(redesign)
            return {
                "status": "completed",
                "provider": "gemini",
                "message": f"AI conceptual preview generated successfully via Gemini ({model_name}).",
                "prompt_used": prompt,
                "redesign": redesign,
            }
        except httpx.TimeoutException:
            return {
                "status": "error",
                "provider": "gemini",
                "message": (
                    f"AI image could not be generated because the Gemini API request timed out. {fallback_note}"
                ),
                "prompt_used": prompt,
                "redesign": None,
            }
        except Exception as exc:
            return {
                "status": "error",
                "provider": "gemini",
                "message": f"AI image could not be generated ({exc}). {fallback_note}",
                "prompt_used": prompt,
                "redesign": None,
            }

    # OpenAI Images Edit integration
    if caps["ai_inpainting_provider"] == "openai":
        try:
            sq = 1024
            img_sq = Image.fromarray(orig_rgb).resize((sq, sq)).convert("RGBA")
            # OpenAI mask: transparent pixels (alpha=0) are editable
            m_sq = Image.fromarray(combined_mask).resize((sq, sq), Image.Resampling.NEAREST)
            mask_rgba = Image.new("RGBA", (sq, sq), (0, 0, 0, 255))
            alpha_inv = Image.eval(m_sq, lambda px: 0 if px > 127 else 255)
            mask_rgba.putalpha(alpha_inv)

            img_buf, mask_buf = BytesIO(), BytesIO()
            img_sq.save(img_buf, format="PNG")
            mask_rgba.save(mask_buf, format="PNG")
            img_buf.seek(0)
            mask_buf.seek(0)

            with httpx.Client(timeout=90.0) as client:
                resp = client.post(
                    "https://api.openai.com/v1/images/edits",
                    headers={"Authorization": f"Bearer {settings.OPENAI_API_KEY}"},
                    data={"model": "gpt-image-1", "prompt": prompt, "size": "1024x1024"},
                    files={
                        "image": ("house.png", img_buf.getvalue(), "image/png"),
                        "mask": ("mask.png", mask_buf.getvalue(), "image/png"),
                    },
                )
            if resp.status_code != 200:
                return {
                    "status": "error",
                    "provider": "openai",
                    "message": f"OpenAI API returned HTTP {resp.status_code}: {resp.text[:250]}",
                    "prompt_used": prompt,
                    "redesign": None,
                }
            data = resp.json()
            b64 = data["data"][0].get("b64_json")
            if b64:
                gen_img = Image.open(BytesIO(base64.b64decode(b64))).convert("RGB")
            else:
                img_url = data["data"][0]["url"]
                with httpx.Client(timeout=60.0) as dl:
                    gen_img = Image.open(BytesIO(dl.get(img_url).content)).convert("RGB")

            gen_img = gen_img.resize((w, h), Image.Resampling.LANCZOS)
            filename = f"project_{project.id}_ai_d{design_version}_{int(time.time())}.jpg"
            out_path = settings.PREVIEWS_DIR / filename
            gen_img.save(out_path, format="JPEG", quality=92)
            rel_url = f"/files/previews/{filename}"

            redesign = RedesignVersion(
                project_id=project.id,
                design_version=design_version,
                design_name=rows[0][0].design_name or f"Design {design_version}",
                method="ai_inpainting",
                image_path=rel_url,
                prompt_used=prompt,
                is_visual_approximation=True,
                status="completed",
                notes="AI-generated conceptual preview via OpenAI image editing API. Not construction-ready.",
            )
            db.add(redesign)
            project.redesigned_image_path = rel_url
            db.commit()
            db.refresh(redesign)
            return {
                "status": "completed",
                "provider": "openai",
                "message": "AI conceptual preview generated successfully.",
                "prompt_used": prompt,
                "redesign": redesign,
            }
        except Exception as exc:
            return {
                "status": "error",
                "provider": "openai",
                "message": f"AI generation failed: {exc}. Your mask-based preview remains available.",
                "prompt_used": prompt,
                "redesign": None,
            }

    return {
        "status": "unavailable",
        "provider": caps["ai_inpainting_provider"],
        "message": (
            f"Provider '{caps['ai_inpainting_provider']}' requires direct endpoint configuration. "
            "Use the Mask-Based Material Overlay preview or configure OpenAI in backend/.env."
        ),
        "prompt_used": prompt,
        "redesign": None,
    }
