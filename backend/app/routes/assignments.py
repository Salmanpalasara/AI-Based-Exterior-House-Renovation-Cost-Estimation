from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.assignment import MaterialAssignment
from app.models.material import Material
from app.models.project import Project
from app.models.region import Region
from app.schemas.material import ApplyPresetRequest, AssignmentCreate, AssignmentResponse
from app.services.project_service import DESIGN_PRESETS, apply_preset_to_project, serialize_assignment

router = APIRouter(prefix="/api/projects/{project_id}/assignments", tags=["Material Assignments"])


@router.get("/presets")
def get_presets(project_id: int):
    return DESIGN_PRESETS


@router.post("/preset")
def apply_preset(
    project_id: int,
    payload: ApplyPresetRequest,
    db: Session = Depends(get_db),
):
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found.")
    try:
        items = apply_preset_to_project(
            db,
            project,
            preset_id=payload.preset_id,
            design_version=payload.design_version,
            design_name=payload.design_name,
        )
        return {
            "message": f"Preset applied to Design {payload.design_version}.",
            "assignments": items,
        }
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("", response_model=AssignmentResponse)
def upsert_assignment(
    project_id: int,
    payload: AssignmentCreate,
    db: Session = Depends(get_db),
):
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found.")

    region = (
        db.query(Region)
        .filter(Region.id == payload.region_id, Region.project_id == project_id)
        .first()
    )
    if not region:
        raise HTTPException(status_code=404, detail="Region not found in this project.")

    mat = db.query(Material).filter(Material.id == payload.material_id).first()
    if not mat:
        raise HTTPException(status_code=404, detail="Material not found.")

    asgn = (
        db.query(MaterialAssignment)
        .filter(
            MaterialAssignment.project_id == project_id,
            MaterialAssignment.region_id == payload.region_id,
            MaterialAssignment.design_version == payload.design_version,
        )
        .first()
    )
    if not asgn:
        asgn = MaterialAssignment(
            project_id=project_id,
            region_id=payload.region_id,
            design_version=payload.design_version,
        )
        db.add(asgn)

    # Snapshot current catalog rates/defaults unless user explicitly supplied overrides
    asgn.material_id = mat.id
    asgn.selected_material_rate = (
        payload.selected_material_rate
        if payload.selected_material_rate is not None
        else mat.material_rate
    )
    asgn.selected_coverage = (
        payload.selected_coverage if payload.selected_coverage is not None else mat.coverage
    )
    asgn.selected_labour_rate = (
        payload.selected_labour_rate
        if payload.selected_labour_rate is not None
        else mat.labour_rate
    )
    asgn.selected_labour_method = (
        payload.selected_labour_method or mat.labour_method
    )
    asgn.selected_wastage_percentage = (
        payload.selected_wastage_percentage
        if payload.selected_wastage_percentage is not None
        else mat.wastage_percentage
    )
    asgn.selected_coats = (
        payload.selected_coats if payload.selected_coats is not None else mat.default_coats
    )
    asgn.selected_tile_width_ft = (
        payload.selected_tile_width_ft
        if payload.selected_tile_width_ft is not None
        else mat.tile_width_ft
    )
    asgn.selected_tile_height_ft = (
        payload.selected_tile_height_ft
        if payload.selected_tile_height_ft is not None
        else mat.tile_height_ft
    )
    asgn.design_name = payload.design_name or f"Design {payload.design_version}"

    project.active_design_version = payload.design_version
    if project.project_status in ("draft", "image_uploaded", "regions_identified"):
        project.project_status = "materials_assigned"

    db.commit()
    db.refresh(asgn)
    return serialize_assignment(asgn, region, mat)


@router.get("", response_model=list[AssignmentResponse])
def list_assignments(
    project_id: int,
    design_version: Optional[int] = Query(default=None, ge=1),
    db: Session = Depends(get_db),
):
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found.")

    q = (
        db.query(MaterialAssignment, Region, Material)
        .join(Region, MaterialAssignment.region_id == Region.id)
        .join(Material, MaterialAssignment.material_id == Material.id)
        .filter(MaterialAssignment.project_id == project_id)
    )
    if design_version is not None:
        q = q.filter(MaterialAssignment.design_version == design_version)
    rows = q.order_by(MaterialAssignment.design_version.asc(), Region.id.asc()).all()
    return [serialize_assignment(a, r, m) for a, r, m in rows]


@router.delete("/{assignment_id}")
def delete_assignment(
    project_id: int, assignment_id: int, db: Session = Depends(get_db)
):
    asgn = (
        db.query(MaterialAssignment)
        .filter(
            MaterialAssignment.id == assignment_id,
            MaterialAssignment.project_id == project_id,
        )
        .first()
    )
    if not asgn:
        raise HTTPException(status_code=404, detail="Assignment not found.")
    db.delete(asgn)
    db.commit()
    return {"message": f"Assignment #{assignment_id} removed."}
