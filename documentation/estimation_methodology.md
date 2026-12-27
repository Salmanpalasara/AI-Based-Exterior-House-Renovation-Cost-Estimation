# Estimation Methodology

## 1. Reference-Based Pixel Scale

When a user supplies a known real-world reference dimension on the front elevation plane:

```text
ft_per_px = Actual Reference Dimension (ft) / Measured Pixel Length (px)
```

*Example*: Entrance door width = `3 ft`, photo width = `120 px` → `3 / 120 = 0.025 ft/px`.

This ratio is applied only as an **approximate single-plane estimate** because camera perspective and lens distortion cause different depths to scale differently.

## 2. Surface Area Calculations

- **Wall Area**: `Gross Area = Width × Height`
- **Opening Subtraction**: `Net Wall Area = max(0, Gross Area − Σ Unique Overlapping Openings)`
  - Windows and doors overlapping a wall by ≥ 50% of the opening bounding box (or explicitly linked via `parent_region_id`) are subtracted once — never double counted.
- **Rectangular Pillar Area**: `Exposed Perimeter × Height`
  - 1 side: `width × height`
  - 2 sides (corner): `(width + depth) × height`
  - 3 sides (wall-attached): `(width + 2 × depth) × height`
  - 4 sides (free-standing): `2 × (width + depth) × height`
- **Balcony Wall Area**: `Width × Height`
- **Railing Length**: Measured horizontal running feet (plus additional exposed sides where entered).
- **Cladding Area**: Deduplicated sum of net surface areas assigned to cladding or panel materials.

## 3. Material Quantity & Wastage Formulas

- **Exterior Paint**:
  ```text
  Base Litres = (Net Area × Coats) / Coverage (sq.ft/litre)
  Required Litres = Base Litres × (1 + Wastage% / 100)
  ```
  *Verified Example*: `((500 × 2) / 100) × 1.10 = 11.0 litres`

- **Exterior Tiles**:
  ```text
  One Tile Area = Tile Width (ft) × Tile Height (ft)
  Required Tiles = ceil((Net Area / One Tile Area) × (1 + Wastage% / 100))
  ```
  *Verified Example*: `ceil((100 / 4) × 1.10) = ceil(27.5) = 28 tiles`

- **Stone Cladding / Texture Finish / Decorative Panels**:
  ```text
  Required Quantity = (Net Area / Coverage) × (1 + Wastage% / 100)
  ```

- **Railings (Glass / Metal)**:
  ```text
  Required Running Ft = Length (rft) × (1 + Wastage% / 100)
  ```

## 4. Cost Estimation Formulas

- **Material Cost**: `Required Quantity × Material Rate`
- **Labour Cost**:
  - Method A (`area`): `Net Area (or Length) × Labour Rate`
  - Method B (`quantity`): `Required Quantity × Labour Rate`
- **Category Total**: `Material Cost + Labour Cost`
- **Grand Total**: `Σ Category Totals`

All rates default to **editable sample values in INR (₹)** and are never presented as verified market prices.
