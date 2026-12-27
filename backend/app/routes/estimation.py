from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.project import Project
from app.schemas.estimation import (
    EstimateResponse,
    ProjectEstimationRequest,
    StandaloneCalculationRequest,
)
from app.services.cost_service import (
    calculate_standalone_estimate,
    generate_project_estimate,
    get_latest_estimate,
)

router = APIRouter(tags=["Cost Estimation"])


@router.post("/api/projects/{project_id}/estimation", response_model=EstimateResponse)
def run_project_estimation(
    project_id: int,
    payload: ProjectEstimationRequest,
    db: Session = Depends(get_db),
):
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found.")
    try:
        return generate_project_estimate(
            db=db,
            project=project,
            design_version=payload.design_version,
            overrides=payload.overrides,
            persist_overrides=payload.persist_overrides,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/api/projects/{project_id}/estimation", response_model=Optional[EstimateResponse])
def fetch_latest_estimation(
    project_id: int,
    design_version: Optional[int] = Query(default=None, ge=1),
    db: Session = Depends(get_db),
):
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found.")
    return get_latest_estimate(db, project_id, design_version=design_version)


@router.post("/api/estimation/calculate")
def standalone_calculation(payload: StandaloneCalculationRequest):
    try:
        return calculate_standalone_estimate(payload)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
