from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models.project import Project
from app.schemas.region import (
    AssistSegmentRequest,
    AssistSegmentResponse,
    RegionCreate,
    RegionResponse,
    RegionUpdate,
)
from app.services.region_service import (
    create_region,
    delete_region,
    get_region_by_id,
    get_regions,
    update_region,
)
from app.services.segmentation_service import assisted_segment_point

router = APIRouter(prefix="/api/projects/{project_id}/regions", tags=["Building Regions"])


def _get_project_or_404(db: Session, project_id: int) -> Project:
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found.")
    return project


@router.post("", response_model=RegionResponse, status_code=status.HTTP_201_CREATED)
def add_region(
    project_id: int, payload: RegionCreate, db: Session = Depends(get_db)
):
    project = _get_project_or_404(db, project_id)
    return create_region(db, project, payload)


@router.get("", response_model=list[RegionResponse])
def list_project_regions(project_id: int, db: Session = Depends(get_db)):
    _get_project_or_404(db, project_id)
    return get_regions(db, project_id)


@router.put("/{region_id}", response_model=RegionResponse)
def edit_region(
    project_id: int,
    region_id: int,
    payload: RegionUpdate,
    db: Session = Depends(get_db),
):
    project = _get_project_or_404(db, project_id)
    region = get_region_by_id(db, project_id, region_id)
    if not region:
        raise HTTPException(status_code=404, detail="Region not found.")
    return update_region(db, project, region, payload)


@router.delete("/{region_id}")
def remove_region(project_id: int, region_id: int, db: Session = Depends(get_db)):
    _get_project_or_404(db, project_id)
    region = get_region_by_id(db, project_id, region_id)
    if not region:
        raise HTTPException(status_code=404, detail="Region not found.")
    delete_region(db, region)
    return {"message": f"Region #{region_id} deleted successfully."}


@router.post("/assist-segment", response_model=AssistSegmentResponse)
def assist_segment(
    project_id: int,
    payload: AssistSegmentRequest,
    db: Session = Depends(get_db),
):
    project = _get_project_or_404(db, project_id)
    if not project.original_image_path:
        raise HTTPException(status_code=400, detail="Upload an image before running segmentation.")
    img_disk = settings.UPLOAD_DIR / Path(project.original_image_path).name
    if not img_disk.exists():
        raise HTTPException(status_code=404, detail="Uploaded image file not found on disk.")
    try:
        return assisted_segment_point(
            image_path=img_disk,
            point_x=payload.point_x,
            point_y=payload.point_y,
            box_padding=payload.box_padding,
            method=payload.method,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Assisted segmentation failed: {exc}. Please draw the polygon manually.",
        )
