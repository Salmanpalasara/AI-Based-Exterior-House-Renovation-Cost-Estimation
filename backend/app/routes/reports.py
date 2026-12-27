import re
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.project import Project
from app.services.report_service import generate_pdf_report

router = APIRouter(prefix="/api/projects/{project_id}", tags=["PDF Report"])


@router.get("/report")
def download_project_report(
    project_id: int,
    design_version: Optional[int] = Query(default=None, ge=1),
    db: Session = Depends(get_db),
):
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found.")
    try:
        pdf_path = generate_pdf_report(db, project, design_version=design_version)
        slug = re.sub(r"[^a-zA-Z0-9_-]+", "_", project.project_name).strip("_") or f"project_{project.id}"
        download_name = f"{slug}_renovation_report.pdf"
        return FileResponse(
            path=str(pdf_path),
            media_type="application/pdf",
            filename=download_name,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"PDF report generation failed: {exc}")
