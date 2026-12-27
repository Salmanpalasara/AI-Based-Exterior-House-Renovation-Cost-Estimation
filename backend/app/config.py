import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent  # backend/
ROOT_DIR = BASE_DIR.parent  # exterior-renovation-system/

load_dotenv(BASE_DIR / ".env")


class Settings:
    APP_NAME: str = "AI-Based Exterior House Renovation & Cost Estimation System"
    APP_VERSION: str = "1.0.0"

    DATABASE_URL: str = os.getenv(
        "DATABASE_URL", f"sqlite:///{(BASE_DIR / 'renovation.db').as_posix()}"
    )

    CORS_ORIGINS: list[str] = [
        o.strip()
        for o in os.getenv(
            "CORS_ORIGINS",
            "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000,http://127.0.0.1:3000",
        ).split(",")
        if o.strip()
    ]

    MAX_UPLOAD_MB: int = int(os.getenv("MAX_UPLOAD_MB", "15"))
    MAX_UPLOAD_BYTES: int = MAX_UPLOAD_MB * 1024 * 1024
    MIN_IMAGE_WIDTH: int = int(os.getenv("MIN_IMAGE_WIDTH", "300"))
    MIN_IMAGE_HEIGHT: int = int(os.getenv("MIN_IMAGE_HEIGHT", "200"))

    UPLOAD_DIR: Path = BASE_DIR / "uploads"
    GENERATED_DIR: Path = BASE_DIR / "generated"
    MASKS_DIR: Path = GENERATED_DIR / "masks"
    PREVIEWS_DIR: Path = GENERATED_DIR / "previews"
    TEXTURES_DIR: Path = GENERATED_DIR / "textures"
    REPORTS_DIR: Path = BASE_DIR / "reports"
    SAMPLE_DATA_DIR: Path = ROOT_DIR / "sample_data"
    SAMPLE_IMAGES_DIR: Path = SAMPLE_DATA_DIR / "sample_images"
    SAMPLE_MATERIALS_PATH: Path = SAMPLE_DATA_DIR / "materials.json"

    AI_IMAGE_PROVIDER: str = os.getenv("AI_IMAGE_PROVIDER", "none").lower()
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
    GEMINI_IMAGE_MODEL: str = os.getenv("GEMINI_IMAGE_MODEL", "gemini-nano-banana-3")
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    REPLICATE_API_TOKEN: str = os.getenv("REPLICATE_API_TOKEN", "")
    REPLICATE_INPAINT_MODEL: str = os.getenv(
        "REPLICATE_INPAINT_MODEL", "stability-ai/stable-diffusion-inpainting"
    )

    SAM_CHECKPOINT_PATH: str = os.getenv("SAM_CHECKPOINT_PATH", "")
    SAM_MODEL_TYPE: str = os.getenv("SAM_MODEL_TYPE", "vit_b")
    SAM_DEVICE: str = os.getenv("SAM_DEVICE", "cpu")


settings = Settings()

for directory in [
    settings.UPLOAD_DIR,
    settings.GENERATED_DIR,
    settings.MASKS_DIR,
    settings.PREVIEWS_DIR,
    settings.TEXTURES_DIR,
    settings.REPORTS_DIR,
    settings.SAMPLE_IMAGES_DIR,
]:
    directory.mkdir(parents=True, exist_ok=True)
