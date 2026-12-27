from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.database import Base, SessionLocal, engine
from app.routes import (
    assignments,
    estimation,
    materials,
    measurements,
    projects,
    redesign,
    reports,
    regions,
    uploads,
)
from app.services.material_service import seed_materials_if_empty
from app.services.segmentation_service import get_ai_capabilities


@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_materials_if_empty(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=(
        "End-to-end backend API for exterior house renovation planning: image validation, "
        "manual and assisted building region selection, material catalog, mask-based and "
        "optional AI-assisted previews, transparent reference-based area measurements, "
        "reusable quantity & cost calculations, and ReportLab PDF generation."
    ),
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Static file serving for uploaded images, masks, textures, previews, and sample photos
app.mount("/files/uploads", StaticFiles(directory=str(settings.UPLOAD_DIR)), name="uploads")
app.mount("/files/masks", StaticFiles(directory=str(settings.MASKS_DIR)), name="masks")
app.mount("/files/previews", StaticFiles(directory=str(settings.PREVIEWS_DIR)), name="previews")
app.mount("/files/textures", StaticFiles(directory=str(settings.TEXTURES_DIR)), name="textures")
app.mount("/files/samples", StaticFiles(directory=str(settings.SAMPLE_IMAGES_DIR)), name="samples")

# Register API routers
app.include_router(projects.router)
app.include_router(uploads.router)
app.include_router(regions.router)
app.include_router(materials.router)
app.include_router(assignments.router)
app.include_router(redesign.router)
app.include_router(measurements.router)
app.include_router(estimation.router)
app.include_router(reports.router)


@app.get("/", tags=["System"])
def root():
    return {
        "application": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "docs": "/docs",
        "health": "/api/health",
    }


@app.get("/api/health", tags=["System"])
def health_check():
    return {"status": "ok", "version": settings.APP_VERSION}


@app.get("/api/capabilities", tags=["System"])
def capabilities():
    return get_ai_capabilities()


@app.get("/api/sample-images", tags=["System"])
def list_sample_images():
    files = []
    for ext in ("*.jpg", "*.jpeg", "*.png"):
        for p in sorted(settings.SAMPLE_IMAGES_DIR.glob(ext)):
            files.append(
                {
                    "filename": p.name,
                    "label": p.stem.replace("_", " ").title(),
                    "url": f"/files/samples/{p.name}",
                }
            )
    return files
