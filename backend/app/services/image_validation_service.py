from io import BytesIO
from pathlib import Path
import uuid

from fastapi import UploadFile
from PIL import Image, UnidentifiedImageError

from app.config import settings
from app.utils.image_utils import compute_image_quality

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png"}
ALLOWED_FORMATS = {"JPEG", "PNG"}


async def validate_and_save_image(file: UploadFile) -> tuple[dict, Path | None]:
    """Validate uploaded image rigorously and save to uploads/ if valid."""
    errors: list[str] = []

    if not file or not file.filename:
        return {
            "valid": False,
            "quality_rating": "invalid",
            "errors": ["No image file was uploaded. Please select a JPG, JPEG, or PNG photo."],
            "warnings": [],
            "recommendations": [],
        }, None

    ext = Path(file.filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        return {
            "valid": False,
            "quality_rating": "invalid",
            "errors": [
                f"Unsupported file extension '{ext or 'none'}'. Allowed formats: JPG, JPEG, PNG."
            ],
            "warnings": [],
            "recommendations": [],
        }, None

    content = await file.read()
    size_bytes = len(content)
    size_mb = round(size_bytes / (1024 * 1024), 2)

    if size_bytes == 0:
        return {
            "valid": False,
            "file_size_bytes": 0,
            "file_size_mb": 0.0,
            "quality_rating": "invalid",
            "errors": ["The uploaded file is empty (0 bytes)."],
            "warnings": [],
            "recommendations": [],
        }, None

    if size_bytes > settings.MAX_UPLOAD_BYTES:
        return {
            "valid": False,
            "file_size_bytes": size_bytes,
            "file_size_mb": size_mb,
            "quality_rating": "invalid",
            "errors": [
                f"File size ({size_mb} MB) exceeds the {settings.MAX_UPLOAD_MB} MB limit."
            ],
            "warnings": [],
            "recommendations": ["Compress or resize the photograph below 15 MB and retry."],
        }, None

    try:
        img = Image.open(BytesIO(content))
        img.verify()  # detects corruption/truncation
        # Re-open after verify() to read metadata and save cleanly
        img = Image.open(BytesIO(content))
        actual_format = (img.format or "").upper()
        width, height = img.size
    except (UnidentifiedImageError, OSError, SyntaxError):
        return {
            "valid": False,
            "file_size_bytes": size_bytes,
            "file_size_mb": size_mb,
            "quality_rating": "invalid",
            "errors": [
                "The file could not be opened as a valid image. It may be corrupted or not an image."
            ],
            "warnings": [],
            "recommendations": ["Export or download a fresh JPG or PNG copy of your house photo."],
        }, None

    if actual_format not in ALLOWED_FORMATS:
        return {
            "valid": False,
            "format": actual_format or "UNKNOWN",
            "file_size_bytes": size_bytes,
            "file_size_mb": size_mb,
            "quality_rating": "invalid",
            "errors": [
                f"Actual image format '{actual_format}' is not supported. Please upload a true JPG or PNG file."
            ],
            "warnings": [],
            "recommendations": [],
        }, None

    if width < settings.MIN_IMAGE_WIDTH or height < settings.MIN_IMAGE_HEIGHT:
        errors.append(
            f"Image dimensions ({width}×{height} px) are too small for reliable region selection "
            f"(minimum {settings.MIN_IMAGE_WIDTH}×{settings.MIN_IMAGE_HEIGHT} px required)."
        )
        return {
            "valid": False,
            "format": actual_format,
            "width": width,
            "height": height,
            "file_size_bytes": size_bytes,
            "file_size_mb": size_mb,
            "quality_rating": "invalid",
            "errors": errors,
            "warnings": [],
            "recommendations": [
                "Upload a clearer, higher-resolution photograph of your house exterior."
            ],
        }, None

    # Save normalized image (handle RGBA PNG or EXIF orientation safely)
    safe_ext = ".png" if actual_format == "PNG" else ".jpg"
    filename = f"house_{uuid.uuid4().hex[:12]}{safe_ext}"
    save_path = settings.UPLOAD_DIR / filename

    # Convert palette/CMYK safely
    if safe_ext == ".jpg" and img.mode not in ("RGB", "L"):
        img = img.convert("RGB")
    elif safe_ext == ".png" and img.mode == "P":
        img = img.convert("RGBA")

    # Handle EXIF orientation if present
    try:
        from PIL import ImageOps
        img = ImageOps.exif_transpose(img)
    except Exception:
        pass

    width, height = img.size
    if safe_ext == ".jpg":
        img.save(save_path, format="JPEG", quality=92)
    else:
        img.save(save_path, format="PNG")

    quality = compute_image_quality(save_path)
    warnings = list(quality.get("warnings", []))
    recommendations = list(quality.get("recommendations", []))

    aspect = width / max(height, 1)
    if aspect > 3.2 or aspect < 0.35:
        warnings.append("Unusual aspect ratio detected; ensure the entire house facade is visible.")

    return {
        "valid": True,
        "format": actual_format,
        "width": width,
        "height": height,
        "file_size_bytes": size_bytes,
        "file_size_mb": size_mb,
        "blur_score": quality["blur_score"],
        "brightness": quality["brightness"],
        "contrast": quality["contrast"],
        "quality_rating": quality["quality_rating"],
        "warnings": warnings,
        "recommendations": recommendations,
        "errors": [],
    }, save_path
