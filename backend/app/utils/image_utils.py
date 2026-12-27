from pathlib import Path
import cv2
import numpy as np
from PIL import Image


def load_image_bgr(path: str | Path) -> np.ndarray:
    img = cv2.imread(str(path), cv2.IMREAD_COLOR)
    if img is None:
        pil_img = Image.open(path).convert("RGB")
        img = cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)
    return img


def load_image_rgb(path: str | Path) -> np.ndarray:
    pil_img = Image.open(path).convert("RGB")
    return np.array(pil_img)


def hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    h = (hex_color or "#E8DFD1").lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    if len(h) != 6:
        return (232, 223, 209)
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def compute_image_quality(path: str | Path) -> dict:
    img_bgr = load_image_bgr(path)
    h, w = img_bgr.shape[:2]
    gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)

    blur_score = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    brightness = float(np.mean(gray))
    contrast = float(np.std(gray))

    warnings = []
    recommendations = []

    if w < 640 or h < 480:
        warnings.append(f"Image resolution is modest ({w}×{h} px).")
        recommendations.append("Use a photo of at least 1280×720 px for easier region outlining.")

    if blur_score < 60:
        warnings.append("The image appears slightly blurry or soft.")
        recommendations.append("Upload a sharper, steady daylight photograph if available.")

    if brightness < 55:
        warnings.append("The image appears dark or underexposed.")
        recommendations.append("Daytime front-elevation photos give much better material previews.")
    elif brightness > 215:
        warnings.append("The image appears overexposed or very bright.")
        recommendations.append("Avoid harsh direct glare on light walls for accurate blending.")

    if contrast < 30:
        warnings.append("Low contrast detected; edges between building sections may be faint.")

    if blur_score >= 100 and 70 <= brightness <= 205 and w >= 800 and h >= 550:
        rating = "good"
    elif blur_score >= 50 and 45 <= brightness <= 220:
        rating = "acceptable"
    else:
        rating = "needs_attention"

    return {
        "width": w,
        "height": h,
        "blur_score": round(blur_score, 2),
        "brightness": round(brightness, 2),
        "contrast": round(contrast, 2),
        "quality_rating": rating,
        "warnings": warnings,
        "recommendations": recommendations,
    }


def make_seamless_tile(texture_rgb: np.ndarray, target_h: int, target_w: int) -> np.ndarray:
    th, tw = texture_rgb.shape[:2]
    reps_y = int(np.ceil(target_h / max(th, 1)))
    reps_x = int(np.ceil(target_w / max(tw, 1)))
    tiled = np.tile(texture_rgb, (reps_y, reps_x, 1))
    return tiled[:target_h, :target_w]
