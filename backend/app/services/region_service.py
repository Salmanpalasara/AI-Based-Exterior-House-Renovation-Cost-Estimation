from pathlib import Path
from sqlalchemy.orm import Session

from app.config import settings
from app.models.project import Project
from app.models.region import Region
from app.schemas.region import RegionCreate, RegionUpdate
from app.utils.mask_utils import save_polygon_mask


def _clamp_polygon(coords: list[list[float]], width: int, height: int) -> list[list[float]]:
    if width <= 0 or height <= 0:
        return coords
    return [
        [
            round(max(0.0, min(float(pt[0]), float(width - 1))), 1),
            round(max(0.0, min(float(pt[1]), float(height - 1))), 1),
        ]
        for pt in coords
    ]


def _generate_region_mask(project: Project, region: Region) -> str | None:
    if not project.image_width or not project.image_height:
        return None
    mask_filename = f"project_{project.id}_region_{region.id}.png"
    mask_path = settings.MASKS_DIR / mask_filename
    save_polygon_mask(
        region.polygon_coordinates,
        project.image_width,
        project.image_height,
        mask_path,
    )
    return f"/files/masks/{mask_filename}"


def create_region(db: Session, project: Project, data: RegionCreate) -> Region:
    coords = _clamp_polygon(
        data.polygon_coordinates,
        project.image_width or 0,
        project.image_height or 0,
    )
    region = Region(
        project_id=project.id,
        label=data.label.strip(),
        region_type=data.region_type,
        polygon_coordinates=coords,
        width=data.width,
        height=data.height,
        depth=data.depth,
        area=data.area,
        length=data.length,
        unit=data.unit,
        measurement_method=data.measurement_method,
        exposed_sides=data.exposed_sides,
        confirmation_status=data.confirmation_status,
        source_type=data.source_type,
        parent_region_id=data.parent_region_id,
    )
    db.add(region)
    db.flush()

    mask_rel = _generate_region_mask(project, region)
    if mask_rel:
        region.mask_path = mask_rel

    if project.project_status == "image_uploaded":
        project.project_status = "regions_identified"

    db.commit()
    db.refresh(region)
    return region


def get_regions(db: Session, project_id: int) -> list[Region]:
    return (
        db.query(Region)
        .filter(Region.project_id == project_id)
        .order_by(Region.id.asc())
        .all()
    )


def get_region_by_id(db: Session, project_id: int, region_id: int) -> Region | None:
    return (
        db.query(Region)
        .filter(Region.project_id == project_id, Region.id == region_id)
        .first()
    )


def update_region(
    db: Session, project: Project, region: Region, data: RegionUpdate
) -> Region:
    updates = data.model_dump(exclude_unset=True)
    if "polygon_coordinates" in updates and updates["polygon_coordinates"] is not None:
        updates["polygon_coordinates"] = _clamp_polygon(
            updates["polygon_coordinates"],
            project.image_width or 0,
            project.image_height or 0,
        )
    for k, v in updates.items():
        setattr(region, k, v)

    if "polygon_coordinates" in updates:
        mask_rel = _generate_region_mask(project, region)
        if mask_rel:
            region.mask_path = mask_rel

    db.commit()
    db.refresh(region)
    return region


def delete_region(db: Session, region: Region) -> None:
    if region.mask_path:
        filename = Path(region.mask_path).name
        mask_file = settings.MASKS_DIR / filename
        if mask_file.exists():
            try:
                mask_file.unlink()
            except OSError:
                pass
    db.delete(region)
    db.commit()
