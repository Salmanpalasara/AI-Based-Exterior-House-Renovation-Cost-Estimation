# System Architecture

## Overview

The **AI-Based Exterior House Renovation & Cost Estimation System** follows a modular full-stack architecture separating presentation, REST API orchestration, image processing, optional AI services, calculation logic, persistence, and PDF reporting.

```text
React + Vite Frontend (Tailwind, React-Konva, Axios)
            │
            ▼  REST / JSON + multipart/form-data
FastAPI Backend (Pydantic Validation + SQLAlchemy ORM)
  ├── routes/       → HTTP controllers & status codes
  ├── services/
  │     ├── image_validation_service.py  (Pillow + OpenCV quality checks)
  │     ├── segmentation_service.py      (Optional SAM + OpenCV GrabCut fallback)
  │     ├── region_service.py            (Polygon CRUD + binary mask generation)
  │     ├── material_service.py          (Catalogue + procedural seamless textures)
  │     ├── redesign_service.py          (Approach A overlay + Approach B AI inpainting)
  │     ├── measurement_service.py       (Reference scale + opening subtraction)
  │     ├── quantity_service.py          (Paint, tile, stone, railing quantities)
  │     ├── cost_service.py              (Material/labour costs + rate snapshots)
  │     ├── project_service.py           (Project hydration & design presets)
  │     └── report_service.py            (5-page ReportLab PDF generation)
  ├── utils/        → Pure math, geometry, image & mask utilities
  └── models/       → SQLite (PostgreSQL-compatible) SQLAlchemy models
```

## Storage & Static Assets

- `backend/uploads/` — Validated original house photographs.
- `backend/generated/masks/` — Rasterized binary PNG masks (`project_{id}_region_{rid}.png`).
- `backend/generated/textures/` — Generated seamless material swatches (256×256 PNG).
- `backend/generated/previews/` — Mask-overlay and optional AI-generated preview images.
- `backend/reports/` — Generated downloadable PDF reports.
- `sample_data/` — Seed material catalogue JSON and built-in sample house exterior photo.

## Key Design Decisions

1. **Single Source of Truth for Calculations**: All geometry, quantity, wastage, and cost math lives strictly in `backend/app/utils/calculations.py` and backend services. Both the interactive UI and the PDF report read the exact same stored estimate payload.
2. **Historical Rate Snapshots**: `material_assignments` stores copies of `selected_material_rate`, `selected_coverage`, `selected_labour_rate`, `selected_coats`, and `selected_wastage_percentage` so later edits to the global catalogue never silently mutate saved project estimates.
3. **Graceful AI Fallbacks**: Manual polygon editing and OpenCV mask-based material overlays work completely offline with zero API keys. Optional SAM segmentation and OpenAI/Replicate inpainting activate cleanly only when credentials are configured.
4. **PostgreSQL Readiness**: All SQLAlchemy models use standard portable column types (`Integer`, `String`, `Float`, `Boolean`, `DateTime(timezone=True)`, `JSON`) with foreign-key cascading.
