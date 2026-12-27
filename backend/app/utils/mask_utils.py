from pathlib import Path
import cv2
import numpy as np


def rasterize_polygon_mask(
    polygon_coordinates: list[list[float]],
    width: int,
    height: int,
) -> np.ndarray:
    """Create a uint8 binary mask (0 or 255) from polygon coordinates."""
    mask = np.zeros((height, width), dtype=np.uint8)
    pts = np.array(
        [[int(round(pt[0])), int(round(pt[1]))] for pt in polygon_coordinates],
        dtype=np.int32,
    )
    if len(pts) >= 3:
        cv2.fillPoly(mask, [pts], 255)
    return mask


def save_polygon_mask(
    polygon_coordinates: list[list[float]],
    width: int,
    height: int,
    output_path: str | Path,
) -> tuple[str, int]:
    """Rasterize and save mask PNG. Returns (output_path_str, pixel_area)."""
    mask = rasterize_polygon_mask(polygon_coordinates, width, height)
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(output_path), mask)
    pixel_area = int(np.count_nonzero(mask))
    return str(output_path), pixel_area


def load_mask(mask_path: str | Path, width: int, height: int) -> np.ndarray:
    mask = cv2.imread(str(mask_path), cv2.IMREAD_GRAYSCALE)
    if mask is None:
        return np.zeros((height, width), dtype=np.uint8)
    if mask.shape[0] != height or mask.shape[1] != width:
        mask = cv2.resize(mask, (width, height), interpolation=cv2.INTER_NEAREST)
    return mask


def feather_mask(mask: np.ndarray, radius: int = 5) -> np.ndarray:
    """Return float32 mask in [0, 1] with soft anti-aliased edges."""
    if radius <= 0:
        return (mask.astype(np.float32)) / 255.0
    k = radius * 2 + 1
    blurred = cv2.GaussianBlur(mask, (k, k), 0)
    return np.clip(blurred.astype(np.float32) / 255.0, 0.0, 1.0)
