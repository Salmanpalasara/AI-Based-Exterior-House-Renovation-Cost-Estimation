from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.estimate import RedesignVersion
from app.models.project import Project
from app.schemas.material import RedesignRequest
from app.services.redesign_service import (
    generate_ai_inpainting_redesign,
    generate_mask_overlay_redesign,
)

router = APIRouter(prefix="/api/projects/{project_id}", tags=["Renovation Preview"])


@router.post("/redesign")
def create_redesign_preview(
    project_id: int,
    payload: RedesignRequest,
    db: Session = Depends(get_db),
):
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found.")

    try:
        if payload.mode == "ai_inpainting":
            result = generate_ai_inpainting_redesign(
                db=db,
                project=project,
                design_version=payload.design_version,
                custom_prompt=payload.custom_prompt,
            )
            rd = result["redesign"]
            return {
                "status": result["status"],
                "provider": result["provider"],
                "message": result["message"],
                "prompt_used": result["prompt_used"],
                "redesign": (
                    {
                        "id": rd.id,
                        "design_version": rd.design_version,
                        "design_name": rd.design_name,
                        "method": rd.method,
                        "image_path": rd.image_path,
                        "prompt_used": rd.prompt_used,
                        "is_visual_approximation": rd.is_visual_approximation,
                        "status": rd.status,
                        "notes": rd.notes,
                        "created_at": rd.created_at,
                    }
                    if rd
                    else None
                ),
            }

        rd = generate_mask_overlay_redesign(
            db=db,
            project=project,
            design_version=payload.design_version,
            blend_strength=payload.blend_strength,
        )
        return {
            "status": "completed",
            "provider": "opencv_mask_overlay",
            "message": "Mask-based exterior renovation preview generated successfully.",
            "prompt_used": rd.prompt_used,
            "redesign": {
                "id": rd.id,
                "design_version": rd.design_version,
                "design_name": rd.design_name,
                "method": rd.method,
                "image_path": rd.image_path,
                "prompt_used": rd.prompt_used,
                "is_visual_approximation": rd.is_visual_approximation,
                "status": rd.status,
                "notes": rd.notes,
                "created_at": rd.created_at,
            },
        }
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Redesign generation failed: {exc}")


@router.get("/redesigns")
def list_redesign_previews(project_id: int, db: Session = Depends(get_db)):
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found.")
    rows = (
        db.query(RedesignVersion)
        .filter(RedesignVersion.project_id == project_id)
        .order_by(RedesignVersion.created_at.desc(), RedesignVersion.id.desc())
        .all()
    )
    return [
        {
            "id": rd.id,
            "design_version": rd.design_version,
            "design_name": rd.design_name,
            "method": rd.method,
            "image_path": rd.image_path,
            "prompt_used": rd.prompt_used,
            "is_visual_approximation": rd.is_visual_approximation,
            "status": rd.status,
            "notes": rd.notes,
            "created_at": rd.created_at,
        }
        for rd in rows
    ]
