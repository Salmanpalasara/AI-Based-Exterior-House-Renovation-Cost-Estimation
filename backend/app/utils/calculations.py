import math
from typing import Optional


def polygon_pixel_area(coords: list[list[float]]) -> float:
    """Shoelace formula for polygon area in square pixels."""
    n = len(coords)
    if n < 3:
        return 0.0
    area = 0.0
    for i in range(n):
        j = (i + 1) % n
        area += coords[i][0] * coords[j][1]
        area -= coords[j][0] * coords[i][1]
    return abs(area) / 2.0


def polygon_bounding_box(coords: list[list[float]]) -> tuple[float, float, float, float]:
    """Returns (min_x, min_y, max_x, max_y)."""
    xs = [pt[0] for pt in coords]
    ys = [pt[1] for pt in coords]
    return min(xs), min(ys), max(xs), max(ys)


def bbox_iou(
    box_a: tuple[float, float, float, float], box_b: tuple[float, float, float, float]
) -> float:
    """Intersection-over-smaller-area ratio to detect openings inside a wall."""
    ax1, ay1, ax2, ay2 = box_a
    bx1, by1, bx2, by2 = box_b
    ix1 = max(ax1, bx1)
    iy1 = max(ay1, by1)
    ix2 = min(ax2, bx2)
    iy2 = min(ay2, by2)
    if ix2 <= ix1 or iy2 <= iy1:
        return 0.0
    inter = (ix2 - ix1) * (iy2 - iy1)
    area_b = max((bx2 - bx1) * (by2 - by1), 1e-6)
    return inter / area_b


def compute_wall_area(width: float, height: float) -> float:
    if width < 0 or height < 0:
        raise ValueError("Width and height must be non-negative.")
    return round(width * height, 2)


def compute_net_wall_area(gross_area: float, opening_area: float) -> float:
    if gross_area < 0 or opening_area < 0:
        raise ValueError("Areas must be non-negative.")
    return round(max(0.0, gross_area - opening_area), 2)


def compute_pillar_area(
    width: float, depth: float, height: float, exposed_sides: int = 4
) -> float:
    """Exposed perimeter * height for rectangular pillar."""
    if width < 0 or depth < 0 or height < 0:
        raise ValueError("Pillar dimensions must be non-negative.")
    if exposed_sides == 1:
        perimeter = width
    elif exposed_sides == 2:
        perimeter = width + depth
    elif exposed_sides == 3:
        perimeter = width + 2 * depth
    else:
        perimeter = 2 * (width + depth)
    return round(perimeter * height, 2)


def compute_paint_quantity(
    area_sqft: float,
    coverage_sqft_per_litre: float,
    coats: int = 2,
    wastage_pct: float = 10.0,
) -> dict:
    if area_sqft < 0:
        raise ValueError("Paintable area cannot be negative.")
    if coverage_sqft_per_litre <= 0:
        raise ValueError("Paint coverage must be greater than zero.")
    if coats < 1:
        raise ValueError("Number of coats must be at least 1.")
    if wastage_pct < 0:
        raise ValueError("Wastage percentage cannot be negative.")

    base_qty = (area_sqft * coats) / coverage_sqft_per_litre
    wastage_qty = base_qty * (wastage_pct / 100.0)
    final_qty = base_qty + wastage_qty
    return {
        "base_quantity": round(base_qty, 2),
        "wastage_quantity": round(wastage_qty, 2),
        "required_quantity": round(final_qty, 2),
        "unit": "litres",
        "formula": f"(({area_sqft:.2f} sq.ft × {coats} coats) / {coverage_sqft_per_litre:.2f}) × (1 + {wastage_pct:.1f}%)",
    }


def compute_tile_quantity(
    area_sqft: float,
    tile_width_ft: float = 2.0,
    tile_height_ft: float = 2.0,
    wastage_pct: float = 10.0,
) -> dict:
    if area_sqft < 0:
        raise ValueError("Tile area cannot be negative.")
    if tile_width_ft <= 0 or tile_height_ft <= 0:
        raise ValueError("Tile dimensions must be greater than zero.")
    if wastage_pct < 0:
        raise ValueError("Wastage percentage cannot be negative.")

    one_tile_area = tile_width_ft * tile_height_ft
    base_tiles = area_sqft / one_tile_area
    with_wastage = base_tiles * (1.0 + wastage_pct / 100.0)
    rounded_tiles = int(math.ceil(with_wastage)) if area_sqft > 0 else 0
    wastage_tiles = max(0.0, rounded_tiles - base_tiles)
    return {
        "base_quantity": round(base_tiles, 2),
        "wastage_quantity": round(wastage_tiles, 2),
        "required_quantity": float(rounded_tiles),
        "unit": "tiles",
        "tile_area_sqft": round(one_tile_area, 2),
        "formula": f"ceil(({area_sqft:.2f} / {one_tile_area:.2f} sq.ft/tile) × (1 + {wastage_pct:.1f}%))",
    }


def compute_area_material_quantity(
    area_sqft: float,
    coverage: float = 1.0,
    wastage_pct: float = 10.0,
    unit: str = "sq.ft",
) -> dict:
    if area_sqft < 0:
        raise ValueError("Surface area cannot be negative.")
    if coverage <= 0:
        raise ValueError("Coverage must be greater than zero.")
    if wastage_pct < 0:
        raise ValueError("Wastage percentage cannot be negative.")

    base_qty = area_sqft / coverage
    wastage_qty = base_qty * (wastage_pct / 100.0)
    final_qty = base_qty + wastage_qty
    return {
        "base_quantity": round(base_qty, 2),
        "wastage_quantity": round(wastage_qty, 2),
        "required_quantity": round(final_qty, 2),
        "unit": unit,
        "formula": f"({area_sqft:.2f} / {coverage:.2f}) × (1 + {wastage_pct:.1f}%)",
    }


def compute_railing_quantity(
    length_ft: float,
    wastage_pct: float = 0.0,
    unit: str = "running ft",
) -> dict:
    if length_ft < 0:
        raise ValueError("Railing length cannot be negative.")
    if wastage_pct < 0:
        raise ValueError("Wastage percentage cannot be negative.")

    base_qty = length_ft
    wastage_qty = base_qty * (wastage_pct / 100.0)
    final_qty = base_qty + wastage_qty
    return {
        "base_quantity": round(base_qty, 2),
        "wastage_quantity": round(wastage_qty, 2),
        "required_quantity": round(final_qty, 2),
        "unit": unit,
        "formula": (
            f"{length_ft:.2f} rft × (1 + {wastage_pct:.1f}%)"
            if wastage_pct > 0
            else f"{length_ft:.2f} running ft"
        ),
    }


def compute_costs(
    required_quantity: float,
    material_rate: float,
    area_or_length: float,
    labour_rate: float,
    labour_method: str = "area",
    coats: int = 1,
) -> dict:
    if material_rate < 0 or labour_rate < 0:
        raise ValueError("Rates cannot be negative.")
    material_cost = round(required_quantity * material_rate, 2)
    if labour_method == "quantity":
        labour_basis = required_quantity
        labour_cost = round(required_quantity * labour_rate, 2)
    else:
        labour_basis = area_or_length
        labour_cost = round(area_or_length * labour_rate, 2)
    total_cost = round(material_cost + labour_cost, 2)
    return {
        "material_cost": material_cost,
        "labour_cost": labour_cost,
        "labour_basis": round(labour_basis, 2),
        "labour_method": labour_method,
        "total_cost": total_cost,
    }


def format_inr(amount: float) -> str:
    return f"₹{amount:,.2f}"
