from sqlalchemy.orm import Session

from app.models.assignment import MaterialAssignment
from app.models.estimate import Estimate
from app.models.material import Material
from app.models.measurement import Measurement
from app.models.project import Project
from app.models.region import Region
from app.schemas.estimation import RateOverride, StandaloneCalculationRequest
from app.services.measurement_service import DEFAULT_ASSUMPTIONS_FT
from app.services.quantity_service import calculate_material_quantity
from app.utils.calculations import compute_costs


def calculate_standalone_estimate(req: StandaloneCalculationRequest) -> dict:
    qty = calculate_material_quantity(
        category=req.category,
        area_sqft=req.area_sqft,
        length_ft=req.length_ft,
        coverage=req.coverage,
        coats=req.coats,
        wastage_percentage=req.wastage_percentage,
        tile_width_ft=req.tile_width_ft,
        tile_height_ft=req.tile_height_ft,
        unit=req.unit,
    )
    basis_for_area_labour = (
        req.length_ft
        if ("railing" in req.category.lower() or req.unit.lower() in ("running ft", "rft"))
        else req.area_sqft
    )
    costs = compute_costs(
        required_quantity=qty["required_quantity"],
        material_rate=req.material_rate,
        area_or_length=basis_for_area_labour,
        labour_rate=req.labour_rate,
        labour_method=req.labour_method,
        coats=req.coats,
    )
    return {
        "material_name": req.material_name,
        "category": req.category,
        "area_sqft": round(req.area_sqft, 2),
        "length_ft": round(req.length_ft, 2),
        "coverage": req.coverage,
        "coats": req.coats,
        "wastage_percentage": req.wastage_percentage,
        "material_rate": req.material_rate,
        "labour_rate": req.labour_rate,
        **qty,
        **costs,
    }


def generate_project_estimate(
    db: Session,
    project: Project,
    design_version: int = 1,
    overrides: list[RateOverride] | None = None,
    persist_overrides: bool = True,
) -> Estimate:
    rows = (
        db.query(MaterialAssignment, Region, Material)
        .join(Region, MaterialAssignment.region_id == Region.id)
        .join(Material, MaterialAssignment.material_id == Material.id)
        .filter(
            MaterialAssignment.project_id == project.id,
            MaterialAssignment.design_version == design_version,
        )
        .order_by(Region.id.asc())
        .all()
    )
    if not rows:
        raise ValueError(
            f"No material assignments found for Design {design_version}. "
            "Assign materials to building regions before generating an estimate."
        )

    override_by_asgn = {o.assignment_id: o for o in (overrides or []) if o.assignment_id}
    override_by_reg = {o.region_id: o for o in (overrides or []) if o.region_id}

    measurement_map = {
        m.region_id: m
        for m in db.query(Measurement).filter(Measurement.project_id == project.id).all()
    }

    line_items = []
    category_totals: dict[str, dict] = {}
    area_summary = {
        "wall_area_sqft": 0.0,
        "balcony_area_sqft": 0.0,
        "pillar_area_sqft": 0.0,
        "parapet_area_sqft": 0.0,
        "cladding_area_sqft": 0.0,
        "railing_length_ft": 0.0,
        "other_area_sqft": 0.0,
        "openings_subtracted_sqft": 0.0,
    }

    total_qty = 0.0
    total_wastage = 0.0
    total_mat_cost = 0.0
    total_lab_cost = 0.0
    grand_total = 0.0
    seen_region_ids: set[int] = set()

    design_name = rows[0][0].design_name or f"Design {design_version}"

    for asgn, region, mat in rows:
        ov = override_by_asgn.get(asgn.id) or override_by_reg.get(region.id)

        mat_rate = ov.material_rate if (ov and ov.material_rate is not None) else asgn.selected_material_rate
        lab_rate = ov.labour_rate if (ov and ov.labour_rate is not None) else asgn.selected_labour_rate
        lab_method = ov.labour_method if (ov and ov.labour_method) else asgn.selected_labour_method
        coverage = ov.coverage if (ov and ov.coverage is not None) else asgn.selected_coverage
        wastage_pct = (
            ov.wastage_percentage
            if (ov and ov.wastage_percentage is not None)
            else asgn.selected_wastage_percentage
        )
        coats = ov.coats if (ov and ov.coats is not None) else asgn.selected_coats
        tw = ov.tile_width_ft if (ov and ov.tile_width_ft is not None) else asgn.selected_tile_width_ft
        th = ov.tile_height_ft if (ov and ov.tile_height_ft is not None) else asgn.selected_tile_height_ft

        if persist_overrides and ov:
            asgn.selected_material_rate = mat_rate
            asgn.selected_labour_rate = lab_rate
            asgn.selected_labour_method = lab_method
            asgn.selected_coverage = coverage
            asgn.selected_wastage_percentage = wastage_pct
            asgn.selected_coats = coats
            if tw is not None:
                asgn.selected_tile_width_ft = tw
            if th is not None:
                asgn.selected_tile_height_ft = th

        meas = measurement_map.get(region.id)
        if meas:
            net_area = meas.net_area if meas.net_area is not None else (meas.area or 0.0)
            gross_area = meas.area or net_area
            sub_open = meas.subtracted_opening_area or 0.0
            length_ft = meas.length or (meas.width or 0.0 if region.region_type == "railing" else 0.0)
            conf_label = meas.confidence_label
            meas_method = meas.measurement_method
            ref_dim = meas.reference_dimension
        else:
            # Clear fallback assumption if user jumped straight to estimate without measuring
            dw, dh, dd = DEFAULT_ASSUMPTIONS_FT.get(region.region_type, (10.0, 6.0, 0.0))
            if region.region_type == "pillar":
                net_area = gross_area = round((dw + 2 * dd) * dh, 2)
                length_ft = 0.0
            elif region.region_type == "railing":
                length_ft = dw
                net_area = gross_area = round(dw * dh, 2)
            else:
                net_area = gross_area = round(dw * dh, 2)
                length_ft = 0.0
            sub_open = 0.0
            conf_label = "Assumption-based estimate"
            meas_method = "assumption"
            ref_dim = "Default residential dimension (user has not entered measurement yet)"

        # Accumulate area summary without double-counting the same physical region
        if region.id not in seen_region_ids:
            seen_region_ids.add(region.id)
            area_summary["openings_subtracted_sqft"] += sub_open
            if region.region_type == "main_wall":
                area_summary["wall_area_sqft"] += net_area
            elif region.region_type == "balcony_wall":
                area_summary["balcony_area_sqft"] += net_area
            elif region.region_type == "pillar":
                area_summary["pillar_area_sqft"] += net_area
            elif region.region_type == "parapet_wall":
                area_summary["parapet_area_sqft"] += net_area
            elif region.region_type == "railing":
                area_summary["railing_length_ft"] += length_ft
            else:
                area_summary["other_area_sqft"] += net_area

            if "cladding" in mat.category.lower() or "panel" in mat.category.lower():
                area_summary["cladding_area_sqft"] += net_area

        qty = calculate_material_quantity(
            category=mat.category,
            area_sqft=net_area,
            length_ft=length_ft,
            coverage=coverage,
            coats=coats,
            wastage_percentage=wastage_pct,
            tile_width_ft=tw,
            tile_height_ft=th,
            unit=mat.unit,
        )

        is_railing = "railing" in mat.category.lower() or region.region_type == "railing"
        measure_value = length_ft if is_railing else net_area
        measure_unit = "running ft" if is_railing else "sq.ft"

        costs = compute_costs(
            required_quantity=qty["required_quantity"],
            material_rate=mat_rate,
            area_or_length=measure_value,
            labour_rate=lab_rate,
            labour_method=lab_method,
            coats=coats,
        )

        line_item = {
            "assignment_id": asgn.id,
            "region_id": region.id,
            "region_label": region.label,
            "region_type": region.region_type,
            "material_id": mat.id,
            "material_name": mat.material_name,
            "category": mat.category,
            "gross_area_sqft": round(gross_area, 2),
            "subtracted_opening_area_sqft": round(sub_open, 2),
            "measure_value": round(measure_value, 2),
            "measure_unit": measure_unit,
            "coverage": coverage,
            "coats": coats,
            "tile_width_ft": tw,
            "tile_height_ft": th,
            "wastage_percentage": wastage_pct,
            "base_quantity": qty["base_quantity"],
            "wastage_quantity": qty["wastage_quantity"],
            "required_quantity": qty["required_quantity"],
            "quantity_unit": qty["unit"],
            "formula": qty["formula"],
            "material_rate": mat_rate,
            "material_cost": costs["material_cost"],
            "labour_rate": lab_rate,
            "labour_method": costs["labour_method"],
            "labour_basis": costs["labour_basis"],
            "labour_cost": costs["labour_cost"],
            "total_cost": costs["total_cost"],
            "confidence_label": conf_label,
            "measurement_method": meas_method,
            "reference_dimension": ref_dim,
            "is_sample_rate": mat.is_sample_rate,
        }
        line_items.append(line_item)

        cat_entry = category_totals.setdefault(
            mat.category,
            {
                "category": mat.category,
                "material_cost": 0.0,
                "labour_cost": 0.0,
                "total_cost": 0.0,
                "regions_count": 0,
            },
        )
        cat_entry["material_cost"] = round(cat_entry["material_cost"] + costs["material_cost"], 2)
        cat_entry["labour_cost"] = round(cat_entry["labour_cost"] + costs["labour_cost"], 2)
        cat_entry["total_cost"] = round(cat_entry["total_cost"] + costs["total_cost"], 2)
        cat_entry["regions_count"] += 1

        total_qty += qty["required_quantity"]
        total_wastage += qty["wastage_quantity"]
        total_mat_cost += costs["material_cost"]
        total_lab_cost += costs["labour_cost"]
        grand_total += costs["total_cost"]

    for k in area_summary:
        area_summary[k] = round(area_summary[k], 2)

    details = {
        "design_version": design_version,
        "design_name": design_name,
        "currency": "INR",
        "currency_symbol": "₹",
        "rate_notice": "Rates shown are configurable sample rates unless manually updated with verified contractor quotes.",
        "area_summary": area_summary,
        "category_breakdown": list(category_totals.values()),
        "line_items": line_items,
        "totals": {
            "material_cost": round(total_mat_cost, 2),
            "labour_cost": round(total_lab_cost, 2),
            "grand_total": round(grand_total, 2),
        },
        "reference_scale": project.reference_scale,
    }

    estimate = Estimate(
        project_id=project.id,
        design_version=design_version,
        material_quantity=round(total_qty, 2),
        wastage_quantity=round(total_wastage, 2),
        material_cost=round(total_mat_cost, 2),
        labour_cost=round(total_lab_cost, 2),
        category_total=round(grand_total, 2),
        grand_total=round(grand_total, 2),
        calculation_details=details,
    )
    db.add(estimate)
    project.project_status = "estimated"
    db.commit()
    db.refresh(estimate)
    return estimate


def get_latest_estimate(
    db: Session, project_id: int, design_version: int | None = None
) -> Estimate | None:
    q = db.query(Estimate).filter(Estimate.project_id == project_id)
    if design_version is not None:
        q = q.filter(Estimate.design_version == design_version)
    return q.order_by(Estimate.created_at.desc(), Estimate.id.desc()).first()
