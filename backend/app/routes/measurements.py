from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.project import Project
from app.schemas.measurement import MeasurementBatchInput, MeasurementResponse
from app.services.measurement_service import list_measurements, save_measurements_batch

router = APIRouter(prefix="/api/projects/{project_id}/measurements", tags=["Measurements"])


@router.post("", response_model=list[MeasurementResponse])
def save_project_measurements(
    project_id: int,
    payload: MeasurementBatchInput,
    db: Session = Depends(get_db),
):
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found.")
    try:
        save_measurements_batch(db, project, payload)
        return list_measurements(db, project_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("", response_model=list[MeasurementResponse])
def get_project_measurements(project_id: int, db: Session = Depends(get_db)):
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found.")
    return list_measurements(db, project_id)
