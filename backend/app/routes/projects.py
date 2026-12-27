from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.project import Project
from app.schemas.project import ProjectCreate, ProjectSummary, ProjectUpdate
from app.services.project_service import get_project_full, serialize_project_summary

router = APIRouter(prefix="/api/projects", tags=["Projects"])


@router.post("", response_model=ProjectSummary, status_code=status.HTTP_201_CREATED)
def create_project(payload: ProjectCreate, db: Session = Depends(get_db)):
    project = Project(
        project_name=payload.project_name,
        description=payload.description,
        project_status="draft",
    )
    db.add(project)
    db.commit()
    db.refresh(project)
    return serialize_project_summary(db, project)


@router.get("", response_model=list[ProjectSummary])
def list_projects(db: Session = Depends(get_db)):
    projects = db.query(Project).order_by(Project.updated_at.desc(), Project.id.desc()).all()
    return [serialize_project_summary(db, p) for p in projects]


@router.get("/{project_id}")
def get_project(project_id: int, db: Session = Depends(get_db)):
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found.")
    return get_project_full(db, project)


@router.put("/{project_id}", response_model=ProjectSummary)
def update_project(
    project_id: int, payload: ProjectUpdate, db: Session = Depends(get_db)
):
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found.")
    updates = payload.model_dump(exclude_unset=True)
    for k, v in updates.items():
        setattr(project, k, v)
    db.commit()
    db.refresh(project)
    return serialize_project_summary(db, project)


@router.delete("/{project_id}", status_code=status.HTTP_200_OK)
def delete_project(project_id: int, db: Session = Depends(get_db)):
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found.")
    db.delete(project)
    db.commit()
    return {"message": f"Project #{project_id} deleted successfully."}
