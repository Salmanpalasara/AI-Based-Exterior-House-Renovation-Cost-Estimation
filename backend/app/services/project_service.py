from sqlalchemy.orm import Session

from app.models.assignment import MaterialAssignment
from app.models.estimate import Estimate, RedesignVersion
from app.models.material import Material
from app.models.project import Project
from app.models.region import Region
from app.services.measurement_service import list_measurements

DESIGN_PRESETS = [
    {
        "id": "design_1_classic_white_stone",
        "design_version": 1,
        "design_name": "Design 1: Classic White & Stone",
        "description": "Weatherproof white exterior paint on main walls paired with natural stone cladding on balcony/accent surfaces.",
        "mapping": {
            "main_wall": "Weatherproof White Exterior Paint",
            "parapet_wall": "Weatherproof White Exterior Paint",
            "roof_edge": "Weatherproof White Exterior Paint",
            "balcony_wall": "Natural Stone Cladding",
            "pillar": "Natural Stone Cladding",
            "decorative_panel": "WPC Timber Fluted Exterior Panels",
            "railing": "Tempered Glass Railing System",
            "gate": "Matte Black MS Metal Railing",
            "other": "Weatherproof White Exterior Paint",
        },
    },
    {
        "id": "design_2_beige_tiles",
        "design_version": 2,
        "design_name": "Design 2: Warm Beige & Exterior Tiles",
        "description": "Warm beige exterior paint on walls complemented by vitrified 2×2 ft exterior tiles and matte black metal railing.",
        "mapping": {
            "main_wall": "Warm Beige Exterior Paint",
            "parapet_wall": "Warm Beige Exterior Paint",
            "roof_edge": "ACP Architectural Exterior Panels",
            "balcony_wall": "Vitrified Exterior Wall Tiles (2x2 ft)",
            "pillar": "Charcoal Textured Elevation Tiles (2x1 ft)",
            "decorative_panel": "Vitrified Exterior Wall Tiles (2x2 ft)",
            "railing": "Matte Black MS Metal Railing",
            "gate": "Matte Black MS Metal Railing",
            "other": "Warm Beige Exterior Paint",
        },
    },
    {
        "id": "design_3_grey_texture_panels",
        "design_version": 3,
        "design_name": "Design 3: Modern Grey & Timber Panels",
        "description": "Grey roller texture finish on walls paired with warm WPC fluted decorative panels and tempered glass railing.",
        "mapping": {
            "main_wall": "Grey Roller Texture Finish",
            "parapet_wall": "Slate Grey Ledger Stone",
            "roof_edge": "ACP Architectural Exterior Panels",
            "balcony_wall": "WPC Timber Fluted Exterior Panels",
            "pillar": "Slate Grey Ledger Stone",
            "decorative_panel": "WPC Timber Fluted Exterior Panels",
            "railing": "Tempered Glass Railing System",
            "gate": "Matte Black MS Metal Railing",
            "other": "Grey Roller Texture Finish",
        },
    },
]


def serialize_project_summary(db: Session, project: Project) -> dict:
    region_count = db.query(Region).filter(Region.project_id == project.id).count()
    latest_est = (
        db.query(Estimate)
        .filter(Estimate.project_id == project.id)
        .order_by(Estimate.created_at.desc(), Estimate.id.desc())
        .first()
    )
    return {
        "id": project.id,
        "project_name": project.project_name,
        "description": project.description,
        "original_image_path": project.original_image_path,
        "redesigned_image_path": project.redesigned_image_path,
        "image_width": project.image_width,
        "image_height": project.image_height,
        "image_quality": project.image_quality,
        "reference_scale": project.reference_scale,
        "active_design_version": project.active_design_version,
        "project_status": project.project_status,
        "region_count": region_count,
        "latest_grand_total": latest_est.grand_total if latest_est else None,
        "created_at": project.created_at,
        "updated_at": project.updated_at,
    }


def serialize_assignment(asgn: MaterialAssignment, region: Region, mat: Material) -> dict:
    return {
        "id": asgn.id,
        "project_id": asgn.project_id,
        "region_id": asgn.region_id,
        "material_id": asgn.material_id,
        "selected_material_rate": asgn.selected_material_rate,
        "selected_coverage": asgn.selected_coverage,
        "selected_labour_rate": asgn.selected_labour_rate,
        "selected_labour_method": asgn.selected_labour_method,
        "selected_wastage_percentage": asgn.selected_wastage_percentage,
        "selected_coats": asgn.selected_coats,
        "selected_tile_width_ft": asgn.selected_tile_width_ft,
        "selected_tile_height_ft": asgn.selected_tile_height_ft,
        "design_version": asgn.design_version,
        "design_name": asgn.design_name,
        "region_label": region.label,
        "region_type": region.region_type,
        "material_name": mat.material_name,
        "material_category": mat.category,
        "material_unit": mat.unit,
        "material_color_hex": mat.color_hex,
        "material_texture_path": mat.texture_path,
        "created_at": asgn.created_at,
        "updated_at": asgn.updated_at,
    }


def get_project_full(db: Session, project: Project) -> dict:
    summary = serialize_project_summary(db, project)
    regions = (
        db.query(Region)
        .filter(Region.project_id == project.id)
        .order_by(Region.id.asc())
        .all()
    )
    asgn_rows = (
        db.query(MaterialAssignment, Region, Material)
        .join(Region, MaterialAssignment.region_id == Region.id)
        .join(Material, MaterialAssignment.material_id == Material.id)
        .filter(MaterialAssignment.project_id == project.id)
        .order_by(MaterialAssignment.design_version.asc(), Region.id.asc())
        .all()
    )
    measurements = list_measurements(db, project.id)
    redesigns = (
        db.query(RedesignVersion)
        .filter(RedesignVersion.project_id == project.id)
        .order_by(RedesignVersion.created_at.desc(), RedesignVersion.id.desc())
        .all()
    )
    estimates = (
        db.query(Estimate)
        .filter(Estimate.project_id == project.id)
        .order_by(Estimate.created_at.desc(), Estimate.id.desc())
        .all()
    )
    latest_by_version: dict[int, dict] = {}
    for e in estimates:
        if e.design_version not in latest_by_version:
            latest_by_version[e.design_version] = {
                "id": e.id,
                "project_id": e.project_id,
                "design_version": e.design_version,
                "material_quantity": e.material_quantity,
                "wastage_quantity": e.wastage_quantity,
                "material_cost": e.material_cost,
                "labour_cost": e.labour_cost,
                "category_total": e.category_total,
                "grand_total": e.grand_total,
                "calculation_details": e.calculation_details,
                "created_at": e.created_at,
            }

    return {
        **summary,
        "regions": regions,
        "assignments": [serialize_assignment(a, r, m) for a, r, m in asgn_rows],
        "measurements": measurements,
        "redesigns": [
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
            for rd in redesigns
        ],
        "latest_estimates": latest_by_version,
        "presets": DESIGN_PRESETS,
    }


def apply_preset_to_project(
    db: Session,
    project: Project,
    preset_id: str,
    design_version: int = 1,
    design_name: str | None = None,
) -> list[dict]:
    preset = next((p for p in DESIGN_PRESETS if p["id"] == preset_id), None)
    if not preset:
        raise ValueError(f"Unknown preset_id '{preset_id}'.")

    regions = (
        db.query(Region)
        .filter(Region.project_id == project.id)
        .order_by(Region.id.asc())
        .all()
    )
    if not regions:
        raise ValueError("Please identify at least one building region before applying a design preset.")

    mats = {m.material_name: m for m in db.query(Material).all()}
    final_name = design_name or preset["design_name"]
    created = []

    for reg in regions:
        if reg.region_type in ("window", "door"):
            continue
        target_mat_name = preset["mapping"].get(reg.region_type)
        if not target_mat_name or target_mat_name not in mats:
            continue
        mat = mats[target_mat_name]
        existing = (
            db.query(MaterialAssignment)
            .filter(
                MaterialAssignment.project_id == project.id,
                MaterialAssignment.region_id == reg.id,
                MaterialAssignment.design_version == design_version,
            )
            .first()
        )
        if not existing:
            existing = MaterialAssignment(
                project_id=project.id,
                region_id=reg.id,
                design_version=design_version,
            )
            db.add(existing)

        existing.material_id = mat.id
        existing.selected_material_rate = mat.material_rate
        existing.selected_coverage = mat.coverage
        existing.selected_labour_rate = mat.labour_rate
        existing.selected_labour_method = mat.labour_method
        existing.selected_wastage_percentage = mat.wastage_percentage
        existing.selected_coats = mat.default_coats
        existing.selected_tile_width_ft = mat.tile_width_ft
        existing.selected_tile_height_ft = mat.tile_height_ft
        existing.design_name = final_name
        db.flush()
        created.append(serialize_assignment(existing, reg, mat))

    project.active_design_version = design_version
    if project.project_status in ("draft", "image_uploaded", "regions_identified"):
        project.project_status = "materials_assigned"

    db.commit()
    return created
