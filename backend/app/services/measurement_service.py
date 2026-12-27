from sqlalchemy.orm import Session

from app.models.measurement import Measurement
from app.models.project import Project
from app.models.region import Region
from app.schemas.measurement import MeasurementBatchInput
from app.utils.calculations import (
    bbox_iou,
    compute_net_wall_area,
    compute_pillar_area,
    compute_wall_area,
    polygon_bounding_box,
)

# Clear, documented default residential assumptions when no user reference is provided
DEFAULT_ASSUMPTIONS_FT = {
    "main_wall": (24.0, 11.0, 0.0),
    "balcony_wall": (12.0, 4.0, 0.0),
    "window": (4.0, 3.75, 0.0),
    "door": (3.0, 7.0, 0.0),
    "pillar": (1.5, 10.0, 1.5),
    "parapet_wall": (24.0, 3.0, 0.0),
    "railing": (15.0, 3.0, 0.0),
    "gate": (10.0, 5.0, 0.0),
    "roof_edge": (24.0, 1.5, 0.0),
    "decorative_panel": (6.0, 8.0, 0.0),
    "other": (10.0, 6.0, 0.0),
}


def _compute_region_metrics(
    region_type: str,
    width: float | None,
    height: float | None,
    depth: float | None,
    area: float | None,
    length: float | None,
    exposed_sides: int,
    subtracted_opening_area: float,
) -> dict:
    if region_type == "railing":
        final_len = length if length is not None else (width or 0.0)
        final_area = area if area is not None else round(final_len * (height or 3.0), 2)
        return {
            "area": round(final_area, 2),
            "net_area": round(final_area, 2),
            "length": round(final_len, 2),
            "unit": "running ft",
            "subtracted_opening_area": 0.0,
        }

    if region_type == "pillar":
        w = width or 0.0
        d = depth if depth is not None else w
        h = height or 0.0
        gross = area if (area is not None and area > 0) else compute_pillar_area(w, d, h, exposed_sides)
        return {
            "area": round(gross, 2),
            "net_area": round(gross, 2),
            "length": None,
            "unit": "sq.ft",
            "subtracted_opening_area": 0.0,
        }

    gross = (
        area
        if (area is not None and area > 0 and (width is None or height is None))
        else compute_wall_area(width or 0.0, height or 0.0)
    )
    if area is not None and area > 0 and (width or 0.0) * (height or 0.0) == 0:
        gross = area

    net = compute_net_wall_area(gross, subtracted_opening_area)
    return {
        "area": round(gross, 2),
        "net_area": round(net, 2),
        "length": length,
        "unit": "sq.ft",
        "subtracted_opening_area": round(subtracted_opening_area, 2),
    }


def save_measurements_batch(
    db: Session, project: Project, payload: MeasurementBatchInput
) -> list[Measurement]:
    regions = db.query(Region).filter(Region.project_id == project.id).all()
    region_map = {r.id: r for r in regions}

    scale_ft_per_px: float | None = None
    ref_summary: str | None = None
    ref_is_assumption = False

    if payload.reference_scale:
        rs = payload.reference_scale
        scale_ft_per_px = rs.actual_value_ft / rs.pixel_length
        ref_is_assumption = rs.is_assumption
        ref_summary = f"{rs.reference_label}: {rs.actual_value_ft:.2f} ft / {rs.pixel_length:.1f} px = {scale_ft_per_px:.4f} ft/px"
        project.reference_scale = {
            **rs.model_dump(),
            "ft_per_px": round(scale_ft_per_px, 6),
            "summary": ref_summary,
        }
    elif project.reference_scale and project.reference_scale.get("ft_per_px"):
        scale_ft_per_px = float(project.reference_scale["ft_per_px"])
        ref_summary = project.reference_scale.get("summary")
        ref_is_assumption = bool(project.reference_scale.get("is_assumption", False))

    # Pre-index existing/incoming entries
    incoming = {item.region_id: item for item in payload.measurements}

    # Build temporary dimensions for all regions so opening subtraction works cleanly
    working: dict[int, dict] = {}
    for r in regions:
        if r.id in incoming:
            item = incoming[r.id]
            w = item.width
            h = item.height
            d = item.depth
            area = item.area
            length = item.length
            exposed = item.exposed_sides or r.exposed_sides or 3
            method = item.measurement_method
            conf = item.confidence_label
            if not conf:
                if method == "user_measured":
                    conf = "User measured"
                elif method == "manual_correction":
                    conf = "Manual correction"
                elif method == "reference_scale":
                    conf = "Reference-based estimate"
                else:
                    conf = "Assumption-based estimate"
            confirmed = item.confirmation_status
            notes = item.notes
            ref_dim = item.reference_dimension or ref_summary
            explicit_sub = item.subtracted_opening_area
        elif payload.auto_estimate_from_reference:
            bx1, by1, bx2, by2 = polygon_bounding_box(r.polygon_coordinates)
            pw = max(1.0, bx2 - bx1)
            ph = max(1.0, by2 - by1)
            if scale_ft_per_px is not None:
                w = round(pw * scale_ft_per_px, 2)
                h = round(ph * scale_ft_per_px, 2)
                d = w if r.region_type == "pillar" else None
                length = w if r.region_type == "railing" else None
                method = "reference_scale"
                conf = "Assumption-based estimate" if ref_is_assumption else "Reference-based estimate"
                ref_dim = ref_summary
                notes = "Scaled from single-plane reference ratio; perspective distortion may affect accuracy."
            else:
                dw, dh, dd = DEFAULT_ASSUMPTIONS_FT.get(r.region_type, (10.0, 6.0, 0.0))
                w, h = dw, dh
                d = dd if r.region_type == "pillar" else None
                length = dw if r.region_type == "railing" else None
                method = "assumption"
                conf = "Assumption-based estimate"
                ref_dim = "Default residential exterior assumption (no reference provided)"
                notes = "Replace with actual door/window or tape measurements before contractor quotes."
            area = None
            exposed = r.exposed_sides or 3
            confirmed = False
            explicit_sub = None
        else:
            continue

        working[r.id] = {
            "region": r,
            "width": w,
            "height": h,
            "depth": d,
            "area": area,
            "length": length,
            "exposed_sides": exposed,
            "method": method,
            "conf": conf,
            "confirmed": confirmed,
            "notes": notes,
            "ref_dim": ref_dim,
            "explicit_sub": explicit_sub,
        }

    # Auto-subtract openings (windows & doors) overlapping wall regions — prevent double counting
    assigned_openings: set[int] = set()
    opening_regions = [
        r for r in regions if r.region_type in ("window", "door") and r.id in working
    ]

    for rid, info in working.items():
        r = info["region"]
        sub_area = info["explicit_sub"] if info["explicit_sub"] is not None else 0.0
        if (
            payload.auto_subtract_openings
            and info["explicit_sub"] is None
            and r.region_type in ("main_wall", "balcony_wall", "parapet_wall")
        ):
            r_box = polygon_bounding_box(r.polygon_coordinates)
            for op in opening_regions:
                if op.id in assigned_openings:
                    continue
                op_info = working[op.id]
                op_area = (
                    op_info["area"]
                    if (op_info["area"] is not None and op_info["area"] > 0)
                    else compute_wall_area(op_info["width"] or 0.0, op_info["height"] or 0.0)
                )
                # Explicit parent match or spatial overlap > 50% of opening bbox
                if op.parent_region_id == r.id or bbox_iou(
                    r_box, polygon_bounding_box(op.polygon_coordinates)
                ) >= 0.5:
                    sub_area += op_area
                    assigned_openings.add(op.id)
        info["sub_area"] = round(sub_area, 2)

    saved: list[Measurement] = []
    for rid, info in working.items():
        r = info["region"]
        metrics = _compute_region_metrics(
            region_type=r.region_type,
            width=info["width"],
            height=info["height"],
            depth=info["depth"],
            area=info["area"],
            length=info["length"],
            exposed_sides=info["exposed_sides"],
            subtracted_opening_area=info["sub_area"],
        )

        m = db.query(Measurement).filter(Measurement.region_id == rid).first()
        if not m:
            m = Measurement(project_id=project.id, region_id=rid)
            db.add(m)

        m.width = info["width"]
        m.height = info["height"]
        m.depth = info["depth"]
        m.area = metrics["area"]
        m.length = metrics["length"]
        m.subtracted_opening_area = metrics["subtracted_opening_area"]
        m.net_area = metrics["net_area"]
        m.exposed_sides = info["exposed_sides"]
        m.unit = metrics["unit"]
        m.measurement_method = info["method"]
        m.reference_dimension = info["ref_dim"]
        m.confidence_label = info["conf"]
        m.confirmation_status = info["confirmed"]
        m.notes = info["notes"]

        # Sync summary metrics back onto Region for convenience
        r.width = m.width
        r.height = m.height
        r.depth = m.depth
        r.area = m.net_area
        r.length = m.length
        r.unit = m.unit
        r.measurement_method = m.measurement_method
        r.exposed_sides = m.exposed_sides

        saved.append(m)

    if saved and project.project_status in ("draft", "image_uploaded", "regions_identified", "preview_generated"):
        project.project_status = "measured"

    db.commit()
    for m in saved:
        db.refresh(m)
    return saved


def list_measurements(db: Session, project_id: int) -> list[dict]:
    rows = (
        db.query(Measurement, Region)
        .join(Region, Measurement.region_id == Region.id)
        .filter(Measurement.project_id == project_id)
        .order_by(Region.id.asc())
        .all()
    )
    out = []
    for m, r in rows:
        out.append(
            {
                "id": m.id,
                "project_id": m.project_id,
                "region_id": m.region_id,
                "region_label": r.label,
                "region_type": r.region_type,
                "width": m.width,
                "height": m.height,
                "depth": m.depth,
                "area": m.area,
                "length": m.length,
                "subtracted_opening_area": m.subtracted_opening_area,
                "net_area": m.net_area,
                "exposed_sides": m.exposed_sides,
                "unit": m.unit,
                "measurement_method": m.measurement_method,
                "reference_dimension": m.reference_dimension,
                "confidence_label": m.confidence_label,
                "confirmation_status": m.confirmation_status,
                "notes": m.notes,
                "created_at": m.created_at,
                "updated_at": m.updated_at,
            }
        )
    return out
