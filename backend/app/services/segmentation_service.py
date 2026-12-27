from pathlib import Path
import cv2
import numpy as np

from app.config import settings
from app.utils.image_utils import load_image_bgr


def get_ai_capabilities() -> dict:
    """Report real, honest availability of optional AI models and APIs."""
    sam_available = False
    sam_reason = "SAM_CHECKPOINT_PATH is not configured."
    if settings.SAM_CHECKPOINT_PATH:
        cp = Path(settings.SAM_CHECKPOINT_PATH)
        if not cp.exists():
            sam_reason = f"Checkpoint file not found at {cp}."
        else:
            try:
                import segment_anything  # noqa: F401
                import torch  # noqa: F401
                sam_available = True
                sam_reason = "Segment Anything Model (SAM) is ready."
            except ImportError:
                sam_reason = "Optional packages 'segment-anything' and 'torch' are not installed."

    inpaint_available = False
    inpaint_provider = settings.AI_IMAGE_PROVIDER
    inpaint_reason = "AI_IMAGE_PROVIDER is set to 'none'. Mask-based material overlay is active."

    if inpaint_provider == "gemini":
        if settings.GEMINI_API_KEY:
            inpaint_available = True
            inpaint_reason = f"Gemini image editing API is configured ({settings.GEMINI_IMAGE_MODEL})."
        else:
            inpaint_reason = "GEMINI_API_KEY is missing in backend/.env."
    elif inpaint_provider == "openai":
        if settings.OPENAI_API_KEY:
            inpaint_available = True
            inpaint_reason = "OpenAI image editing API is configured."
        else:
            inpaint_reason = "OPENAI_API_KEY is missing in backend/.env."
    elif inpaint_provider == "replicate":
        if settings.REPLICATE_API_TOKEN:
            inpaint_available = True
            inpaint_reason = f"Replicate inpainting API is configured ({settings.REPLICATE_INPAINT_MODEL})."
        else:
            inpaint_reason = "REPLICATE_API_TOKEN is missing in backend/.env."

    return {
        "sam_available": sam_available,
        "sam_status": sam_reason,
        "cv_grabcut_available": True,
        "cv_grabcut_note": "OpenCV GrabCut click-assisted boundary suggestion is available locally.",
        "manual_selection_available": True,
        "mask_overlay_available": True,
        "ai_inpainting_available": inpaint_available,
        "ai_inpainting_provider": inpaint_provider,
        "ai_inpainting_status": inpaint_reason,
    }


def _contour_to_polygon(mask: np.ndarray, click_x: float, click_y: float) -> list[list[float]]:
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not contours:
        return []

    # Prefer contour containing the clicked point, otherwise largest
    selected = None
    best_area = 0.0
    for c in contours:
        area = cv2.contourArea(c)
        if area < 150:
            continue
        inside = cv2.pointPolygonTest(c, (float(click_x), float(click_y)), False)
        if inside >= 0:
            selected = c
            break
        if area > best_area:
            best_area = area
            selected = c

    if selected is None:
        return []

    peri = cv2.arcLength(selected, True)
    approx = cv2.approxPolyDP(selected, 0.015 * peri, True)
    pts = [[round(float(p[0][0]), 1), round(float(p[0][1]), 1)] for p in approx]
    if len(pts) < 3:
        x, y, w, h = cv2.boundingRect(selected)
        pts = [[float(x), float(y)], [float(x + w), float(y)], [float(x + w), float(y + h)], [float(x), float(y + h)]]
    return pts


def suggest_region_with_sam(image_path: str | Path, x: float, y: float) -> list[list[float]]:
    from segment_anything import SamPredictor, sam_model_registry  # type: ignore

    img_bgr = load_image_bgr(image_path)
    img_rgb = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)
    sam = sam_model_registry[settings.SAM_MODEL_TYPE](checkpoint=settings.SAM_CHECKPOINT_PATH)
    sam.to(device=settings.SAM_DEVICE)
    predictor = SamPredictor(sam)
    predictor.set_image(img_rgb)

    masks, scores, _ = predictor.predict(
        point_coords=np.array([[x, y]]),
        point_labels=np.array([1]),
        multimask_output=True,
    )
    best_idx = int(np.argmax(scores))
    best_mask = (masks[best_idx].astype(np.uint8)) * 255
    return _contour_to_polygon(best_mask, x, y)


def suggest_region_with_grabcut(
    image_path: str | Path, x: float, y: float, box_padding: int = 120
) -> list[list[float]]:
    """Local OpenCV GrabCut fallback around a clicked point (non-semantic)."""
    img_bgr = load_image_bgr(image_path)
    h, w = img_bgr.shape[:2]

    # Downscale for snappy interactive response
    scale = 1.0
    max_dim = 720
    if max(h, w) > max_dim:
        scale = max_dim / float(max(h, w))
        work_img = cv2.resize(img_bgr, (int(w * scale), int(h * scale)))
    else:
        work_img = img_bgr.copy()

    wh, ww = work_img.shape[:2]
    sx = int(np.clip(round(x * scale), 2, ww - 3))
    sy = int(np.clip(round(y * scale), 2, wh - 3))
    pad = max(30, int(round(box_padding * scale)))

    x1 = max(1, sx - pad)
    y1 = max(1, sy - pad)
    x2 = min(ww - 2, sx + pad)
    y2 = min(wh - 2, sy + pad)

    rect = (x1, y1, max(10, x2 - x1), max(10, y2 - y1))
    gc_mask = np.zeros((wh, ww), np.uint8)
    bgd_model = np.zeros((1, 65), np.float64)
    fgd_model = np.zeros((1, 65), np.float64)

    cv2.grabCut(work_img, gc_mask, rect, bgd_model, fgd_model, 3, cv2.GC_INIT_WITH_RECT)

    # Mark a small seed around the clicked point as definite foreground and refine once
    seed_r = max(6, pad // 6)
    cv2.circle(gc_mask, (sx, sy), seed_r, cv2.GC_FGD, -1)
    cv2.grabCut(work_img, gc_mask, None, bgd_model, fgd_model, 2, cv2.GC_INIT_WITH_MASK)

    bin_mask = np.where((gc_mask == cv2.GC_FGD) | (gc_mask == cv2.GC_PR_FGD), 255, 0).astype(
        np.uint8
    )

    kernel = np.ones((5, 5), np.uint8)
    bin_mask = cv2.morphologyEx(bin_mask, cv2.MORPH_CLOSE, kernel)
    bin_mask = cv2.morphologyEx(bin_mask, cv2.MORPH_OPEN, kernel)

    poly = _contour_to_polygon(bin_mask, sx, sy)
    if not poly:
        # Clean bounding fallback around clicked area so user can adjust
        fx1, fy1 = max(0.0, x - box_padding * 0.6), max(0.0, y - box_padding * 0.6)
        fx2, fy2 = min(float(w - 1), x + box_padding * 0.6), min(float(h - 1), y + box_padding * 0.6)
        return [[round(fx1, 1), round(fy1, 1)], [round(fx2, 1), round(fy1, 1)], [round(fx2, 1), round(fy2, 1)], [round(fx1, 1), round(fy2, 1)]]

    return [[round(pt[0] / scale, 1), round(pt[1] / scale, 1)] for pt in poly]


def assisted_segment_point(
    image_path: str | Path,
    point_x: float,
    point_y: float,
    box_padding: int = 120,
    method: str = "auto",
) -> dict:
    caps = get_ai_capabilities()

    if method in ("auto", "sam") and caps["sam_available"]:
        try:
            poly = suggest_region_with_sam(image_path, point_x, point_y)
            if len(poly) >= 3:
                return {
                    "method_used": "sam",
                    "is_ai_model": True,
                    "label_notice": "SAM generated a boundary mask only — please assign the correct building component label and refine vertices if needed.",
                    "polygon_coordinates": poly,
                    "confidence_note": "Generated using pretrained Segment Anything Model (SAM).",
                }
        except Exception:
            if method == "sam":
                raise

    poly = suggest_region_with_grabcut(image_path, point_x, point_y, box_padding)
    return {
        "method_used": "cv_grabcut",
        "is_ai_model": False,
        "label_notice": (
            "Suggested via OpenCV GrabCut (local non-AI fallback because SAM is not configured). "
            "Please verify the boundary and assign the building component type manually."
        ),
        "polygon_coordinates": poly,
        "confidence_note": "Color/edge-based local segmentation suggestion — review vertices before confirming.",
    }
