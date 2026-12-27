from app.utils.calculations import (
    compute_area_material_quantity,
    compute_paint_quantity,
    compute_railing_quantity,
    compute_tile_quantity,
)


def calculate_material_quantity(
    category: str,
    area_sqft: float = 0.0,
    length_ft: float = 0.0,
    coverage: float = 1.0,
    coats: int = 1,
    wastage_percentage: float = 10.0,
    tile_width_ft: float | None = None,
    tile_height_ft: float | None = None,
    unit: str = "sq.ft",
) -> dict:
    """Unified reusable backend quantity calculation service."""
    cat = (category or "").lower()

    if "paint" in cat:
        return compute_paint_quantity(
            area_sqft=area_sqft,
            coverage_sqft_per_litre=coverage,
            coats=coats,
            wastage_pct=wastage_percentage,
        )

    if "tile" in cat:
        tw = tile_width_ft or 2.0
        th = tile_height_ft or 2.0
        if (tile_width_ft is None or tile_height_ft is None) and coverage > 0:
            # Infer square tile edge from coverage if not explicitly passed
            tw = th = round(coverage**0.5, 4)
        return compute_tile_quantity(
            area_sqft=area_sqft,
            tile_width_ft=tw,
            tile_height_ft=th,
            wastage_pct=wastage_percentage,
        )

    if "railing" in cat or unit.lower() in ("running ft", "rft", "ft"):
        basis_len = length_ft if length_ft > 0 else area_sqft
        return compute_railing_quantity(
            length_ft=basis_len,
            wastage_pct=wastage_percentage,
            unit="running ft",
        )

    # Stone cladding, texture finish, decorative exterior panels, custom
    return compute_area_material_quantity(
        area_sqft=area_sqft,
        coverage=coverage if coverage > 0 else 1.0,
        wastage_pct=wastage_percentage,
        unit=unit or "sq.ft",
    )
