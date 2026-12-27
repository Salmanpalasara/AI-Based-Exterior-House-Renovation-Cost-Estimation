import shutil
import uuid
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models.project import Project
from app.services.image_validation_service import validate_and_save_image
from app.services.project_service import serialize_project_summary
from app.utils.image_utils import compute_image_quality

router = APIRouter(prefix="/api/projects", tags=["Image Upload & Validation"])


@router.post("/upload")
async def upload_house_image(
    file: UploadFile = File(...),
    project_id: Optional[int] = Form(default=None),
    project_name: Optional[str] = Form(default=None),
    description: Optional[str] = Form(default=None),
    db: Session = Depends(get_db),
):
    validation, saved_path = await validate_and_save_image(file)
    if not validation["valid"] or saved_path is None:
        raise HTTPException(status_code=400, detail=validation)

    rel_url = f"/files/uploads/{saved_path.name}"

    if project_id is not None:
        project = db.query(Project).filter(Project.id == project_id).first()
        if not project:
            raise HTTPException(status_code=404, detail="Project not found.")
        if project_name and project_name.strip():
            project.project_name = project_name.strip()
        if description is not None:
            project.description = description
    else:
        name = (project_name or "").strip()
        if not name:
            raise HTTPException(
                status_code=400,
                detail={"errors": ["Project name is required when creating a new project."]},
            )
        project = Project(project_name=name, description=description)
        db.add(project)

    project.original_image_path = rel_url
    project.image_width = validation["width"]
    project.image_height = validation["height"]
    project.image_quality = validation
    if project.project_status == "draft":
        project.project_status = "image_uploaded"

    db.commit()
    db.refresh(project)

    return {
        "message": "Image uploaded and validated successfully.",
        "project": serialize_project_summary(db, project),
        "validation": validation,
    }


@router.post("/{project_id}/use-sample-image")
def use_sample_image(
    project_id: int,
    filename: str = "modern_house_sample.jpg",
    db: Session = Depends(get_db),
):
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found.")

    safe_name = Path(filename).name
    sample_file = settings.SAMPLE_IMAGES_DIR / safe_name
    if not sample_file.exists():
        raise HTTPException(status_code=404, detail=f"Sample image '{safe_name}' not found.")

    dest_name = f"house_sample_{uuid.uuid4().hex[:8]}{sample_file.suffix.lower()}"
    dest_path = settings.UPLOAD_DIR / dest_name
    shutil.copy2(sample_file, dest_path)

    quality = compute_image_quality(dest_path)
    validation = {
        "valid": True,
        "format": sample_file.suffix.lstrip(".").upper().replace("JPG", "JPEG"),
        "width": quality["width"],
        "height": quality["height"],
        "file_size_bytes": dest_path.stat().st_size,
        "file_size_mb": round(dest_path.stat().st_size / (1024 * 1024), 2),
        "blur_score": quality["blur_score"],
        "brightness": quality["brightness"],
        "contrast": quality["contrast"],
        "quality_rating": quality["quality_rating"],
        "warnings": quality["warnings"],
        "recommendations": quality["recommendations"],
        "errors": [],
    }

    project.original_image_path = f"/files/uploads/{dest_name}"
    project.image_width = quality["width"]
    project.image_height = quality["height"]
    project.image_quality = validation
    if project.project_status == "draft":
        project.project_status = "image_uploaded"

    db.commit()
    db.refresh(project)
    return {
        "message": "Sample exterior house image loaded and validated.",
        "project": serialize_project_summary(db, project),
        "validation": validation,
    }
