from io import BytesIO
import json
import re
import uuid
from pathlib import Path
from fastapi import UploadFile
import numpy as np
from PIL import Image, ImageDraw
from sqlalchemy.orm import Session

from app.config import settings
from app.models.material import Material
from app.schemas.material import MaterialCreate, MaterialUpdate
from app.utils.image_utils import hex_to_rgb

ALLOWED_MATERIAL_IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp"}
HEX_COLOR_RE = re.compile(r"^#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})$")


def _slugify(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")


def generate_texture_swatch(material_name: str, category: str, color_hex: str) -> str:
    """Create a realistic seamless 256x256 procedural texture preview per material category."""
    slug = _slugify(material_name)
    filename = f"{slug}.png"
    out_path = settings.TEXTURES_DIR / filename

    size = 256
    base_rgb = np.array(hex_to_rgb(color_hex), dtype=np.float32)
    rng = np.random.default_rng(abs(hash(material_name)) % (2**32))

    cat = category.lower()

    if "stone" in cat:
        canvas = np.zeros((size, size, 3), dtype=np.float32)
        rows = 8
        row_h = size // rows
        for r in range(rows):
            y1 = r * row_h
            y2 = size if r == rows - 1 else (r + 1) * row_h
            x = -int(rng.integers(0, 40)) if r % 2 else 0
            while x < size:
                bw = int(rng.integers(48, 86))
                x1 = max(0, x)
                x2 = min(size, x + bw)
                shade = rng.uniform(0.80, 1.15)
                # Natural cohesive stone tone (warm-neutral variation instead of random RGB hues)
                warm_shift = rng.uniform(-5, 5)
                tint = np.array([warm_shift, warm_shift * 0.4, -warm_shift * 0.6], dtype=np.float32)
                color = np.clip(base_rgb * shade + tint, 28, 240)
                if x2 > x1:
                    canvas[y1:y2, x1:x2] = color
                    # Rough natural stone micro-grain
                    grain = rng.normal(0, 7.5, size=(y2 - y1, x2 - x1, 1))
                    canvas[y1:y2, x1:x2] = np.clip(canvas[y1:y2, x1:x2] + grain, 20, 245)
                    # Subtle mortar lines
                    canvas[y1 : min(y1 + 2, y2), x1:x2] *= 0.62
                    canvas[y1:y2, x1 : min(x1 + 2, x2)] *= 0.62
                x += bw
        img = Image.fromarray(canvas.astype(np.uint8), mode="RGB")

    elif "tile" in cat:
        canvas = np.full((size, size, 3), base_rgb, dtype=np.float32)
        cols, rows = (4, 8) if "2x1" in material_name.lower() else (4, 4)
        tw, th = size // cols, size // rows
        for r in range(rows):
            for c in range(cols):
                y1, y2 = r * th, (r + 1) * th
                x1, x2 = c * tw, (c + 1) * tw
                shade = rng.uniform(0.92, 1.07)
                tile_color = np.clip(base_rgb * shade, 20, 245)
                canvas[y1:y2, x1:x2] = tile_color
                grain = rng.normal(0, 4.5, size=(y2 - y1, x2 - x1, 1))
                canvas[y1:y2, x1:x2] = np.clip(canvas[y1:y2, x1:x2] + grain, 20, 250)
        # Clean grout lines
        grout = np.clip(base_rgb * 0.68, 25, 210)
        for r in range(rows):
            y = r * th
            canvas[y : y + 2, :] = grout
        for c in range(cols):
            x = c * tw
            canvas[:, x : x + 2] = grout
        img = Image.fromarray(canvas.astype(np.uint8), mode="RGB")

    elif "texture" in cat:
        # Stucco/mineral plaster finish
        fine = rng.normal(0, 12, size=(size, size, 1))
        low = rng.normal(0, 8, size=(size // 8, size // 8, 1))
        low_up = np.array(
            Image.fromarray(np.clip(low[:, :, 0] + 128, 0, 255).astype(np.uint8)).resize(
                (size, size), Image.Resampling.BILINEAR
            ),
            dtype=np.float32,
        )[:, :, None] - 128.0
        canvas = np.clip(base_rgb + fine + low_up * 0.85, 20, 248)
        img = Image.fromarray(canvas.astype(np.uint8), mode="RGB")

    elif "panel" in cat:
        if "timber" in material_name.lower() or "wood" in material_name.lower() or "wpc" in material_name.lower():
            # Vertical fluted timber slats
            canvas = np.zeros((size, size, 3), dtype=np.float32)
            slat_w = 16
            for x in range(0, size, slat_w):
                shade = rng.uniform(0.88, 1.08)
                col = np.clip(base_rgb * shade, 20, 245)
                canvas[:, x : x + slat_w] = col
                # Dark shadow groove
                canvas[:, x : x + 3] = col * 0.36
                canvas[:, x + slat_w - 2 : x + slat_w] = col * 0.72
                # Vertical wood grain streaks
                streak = rng.normal(0, 5.5, size=(1, slat_w, 1))
                canvas[:, x : x + slat_w] = np.clip(canvas[:, x : x + slat_w] + streak, 10, 250)
            img = Image.fromarray(canvas.astype(np.uint8), mode="RGB")
        else:
            # ACP architectural panel seams
            canvas = np.full((size, size, 3), base_rgb, dtype=np.float32)
            grain = rng.normal(0, 3.0, size=(size, size, 1))
            canvas = np.clip(canvas + grain, 15, 245)
            seam = np.clip(base_rgb * 0.45, 10, 180)
            canvas[0:3, :] = seam
            canvas[size // 2 : size // 2 + 3, :] = seam
            canvas[:, 0:3] = seam
            canvas[:, size // 2 : size // 2 + 3] = seam
            img = Image.fromarray(canvas.astype(np.uint8), mode="RGB")

    elif "glass" in cat:
        # Soft tinted glass with diagonal sheen + clean top rail
        canvas = np.full((size, size, 3), base_rgb, dtype=np.float32)
        yy, xx = np.mgrid[0:size, 0:size]
        sheen = np.exp(-(((xx + yy - size * 0.9) / 48.0) ** 2)) * 55.0
        sheen2 = np.exp(-(((xx + yy - size * 1.45) / 28.0) ** 2)) * 32.0
        canvas = np.clip(canvas + sheen[:, :, None] + sheen2[:, :, None], 30, 252)
        img = Image.fromarray(canvas.astype(np.uint8), mode="RGB")
        draw = ImageDraw.Draw(img)
        draw.rectangle([0, 0, size, 16], fill=(195, 205, 212))
        draw.rectangle([0, size - 10, size, size], fill=(140, 152, 160))
        draw.line([size // 2, 16, size // 2, size - 10], fill=(175, 190, 200), width=4)

    elif "metal" in cat:
        canvas = np.full((size, size, 3), (218, 224, 230), dtype=np.float32)
        img = Image.fromarray(canvas.astype(np.uint8), mode="RGB")
        draw = ImageDraw.Draw(img)
        bar_rgb = tuple(int(c) for c in np.clip(base_rgb, 15, 220))
        draw.rectangle([0, 0, size, 14], fill=bar_rgb)
        draw.rectangle([0, size - 14, size, size], fill=bar_rgb)
        for y in range(42, size - 20, 44):
            draw.rectangle([0, y, size, y + 10], fill=bar_rgb)
        for x in [0, size // 2 - 5, size - 10]:
            draw.rectangle([x, 0, x + 10, size], fill=bar_rgb)

    else:
        # Smooth matte exterior paint with micro roller grain
        grain = rng.normal(0, 2.5, size=(size, size, 1))
        canvas = np.clip(base_rgb + grain, 15, 252)
        img = Image.fromarray(canvas.astype(np.uint8), mode="RGB")

    img.save(out_path, format="PNG")
    return f"/files/textures/{filename}"


def validate_hex_color(color_hex: str | None) -> str | None:
    if color_hex is None:
        return None
    cleaned = color_hex.strip()
    if not cleaned:
        return None
    if not HEX_COLOR_RE.match(cleaned):
        raise ValueError("Invalid color hex format. Use #RGB or #RRGGBB.")
    return cleaned.upper()


async def validate_and_save_material_image(material_name: str, upload_file: UploadFile) -> str:
    """Validate and save a custom uploaded material/tile image into TEXTURES_DIR."""
    filename = upload_file.filename or ""
    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_MATERIAL_IMAGE_EXTS:
        raise ValueError(
            "Unsupported image format. Upload a JPG, JPEG, PNG, or WEBP image."
        )

    raw_bytes = await upload_file.read()
    if not raw_bytes:
        raise ValueError("Uploaded image file is empty.")
    if len(raw_bytes) > settings.MAX_UPLOAD_BYTES:
        raise ValueError(
            f"Image exceeds maximum allowed size of {settings.MAX_UPLOAD_MB} MB."
        )

    try:
        with Image.open(BytesIO(raw_bytes)) as check_img:
            check_img.verify()
        with Image.open(BytesIO(raw_bytes)) as img:
            if img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info):
                rgba = img.convert("RGBA")
                bg = Image.new("RGB", rgba.size, (255, 255, 255))
                bg.paste(rgba, mask=rgba.split()[3])
                rgb_img = bg
            else:
                rgb_img = img.convert("RGB")
    except Exception as exc:
        raise ValueError(f"Uploaded file is not a valid image: {exc}") from exc

    # Cap huge photos while preserving aspect ratio for crisp fast tiling/previews
    max_dim = 1024
    if max(rgb_img.size) > max_dim:
        rgb_img.thumbnail((max_dim, max_dim), Image.Resampling.LANCZOS)

    slug = _slugify(material_name) or "material"
    out_name = f"custom_{slug}_{uuid.uuid4().hex[:8]}.png"
    out_path = settings.TEXTURES_DIR / out_name
    rgb_img.save(out_path, format="PNG")
    return f"/files/textures/{out_name}"


def seed_materials_if_empty(db: Session) -> None:
    if db.query(Material).count() > 0:
        # Ensure procedural texture files exist on disk even if regenerated
        for mat in db.query(Material).all():
            if mat.texture_path and mat.color_hex:
                fp = settings.TEXTURES_DIR / Path(mat.texture_path).name
                if not fp.exists():
                    generate_texture_swatch(mat.material_name, mat.category, mat.color_hex)
        return

    if not settings.SAMPLE_MATERIALS_PATH.exists():
        return

    raw = json.loads(settings.SAMPLE_MATERIALS_PATH.read_text(encoding="utf-8"))
    for item in raw:
        tex_path = generate_texture_swatch(
            item["material_name"],
            item["category"],
            item.get("color_hex", "#E8DFD1"),
        )
        mat = Material(
            material_name=item["material_name"],
            category=item["category"],
            description=item.get("description"),
            unit=item["unit"],
            coverage=item.get("coverage", 1.0),
            default_coats=item.get("default_coats", 1),
            tile_width_ft=item.get("tile_width_ft"),
            tile_height_ft=item.get("tile_height_ft"),
            material_rate=item["material_rate"],
            labour_rate=item["labour_rate"],
            labour_method=item.get("labour_method", "area"),
            wastage_percentage=item.get("wastage_percentage", 10.0),
            color_hex=item.get("color_hex", "#E8DFD1"),
            texture_path=tex_path,
            applicable_regions=item.get("applicable_regions", []),
            is_sample_rate=item.get("is_sample_rate", True),
        )
        db.add(mat)
    db.commit()


def list_materials(db: Session, category: str | None = None) -> list[Material]:
    q = db.query(Material)
    if category:
        q = q.filter(Material.category.ilike(category))
    return q.order_by(Material.category.asc(), Material.id.asc()).all()


def create_material(
    db: Session,
    data: MaterialCreate,
    custom_texture_path: str | None = None,
) -> Material:
    payload = data.model_dump()
    if custom_texture_path:
        payload["color_hex"] = None
        tex_path = custom_texture_path
    else:
        color = validate_hex_color(payload.get("color_hex")) or "#E8DFD1"
        payload["color_hex"] = color
        tex_path = generate_texture_swatch(data.material_name, data.category, color)
    mat = Material(
        **payload,
        texture_path=tex_path,
    )
    db.add(mat)
    db.commit()
    db.refresh(mat)
    return mat


def update_material(
    db: Session,
    mat: Material,
    data: MaterialUpdate,
    appearance_mode: str | None = None,
    custom_texture_path: str | None = None,
) -> Material:
    updates = data.model_dump(exclude_unset=True)
    for k, v in updates.items():
        setattr(mat, k, v)

    if appearance_mode == "image" or custom_texture_path:
        mat.color_hex = None
        if custom_texture_path:
            mat.texture_path = custom_texture_path
    elif appearance_mode == "color":
        color = validate_hex_color(mat.color_hex) or "#E8DFD1"
        mat.color_hex = color
        mat.texture_path = generate_texture_swatch(mat.material_name, mat.category, color)
    elif mat.color_hex and any(k in updates for k in ("color_hex", "material_name", "category")):
        color = validate_hex_color(mat.color_hex) or "#E8DFD1"
        mat.color_hex = color
        mat.texture_path = generate_texture_swatch(mat.material_name, mat.category, color)

    db.commit()
    db.refresh(mat)
    return mat
