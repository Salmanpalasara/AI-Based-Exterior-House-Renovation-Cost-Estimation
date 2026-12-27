# API Documentation Summary

Interactive Swagger UI is served automatically by FastAPI at: **`http://127.0.0.1:8000/docs`**

## System
- `GET /api/health` — Backend liveness check.
- `GET /api/capabilities` — Honest runtime status of SAM, OpenCV GrabCut fallback, mask overlay, and AI inpainting configuration.
- `GET /api/sample-images` — List built-in sample house photographs.

## Projects
- `POST /api/projects` — Create a new renovation project.
- `GET /api/projects` — List all saved projects with summary counts and latest total.
- `GET /api/projects/{project_id}` — Fetch full hydrated project (regions, assignments, measurements, redesigns, estimates, presets).
- `PUT /api/projects/{project_id}` — Update project metadata or active design version.
- `DELETE /api/projects/{project_id}` — Delete project and cascade related records.

## Image Upload & Validation
- `POST /api/projects/upload` — Multipart upload (`file`, optional `project_id`, `project_name`, `description`). Validates format, integrity, size, dimensions, blur, brightness, and contrast.
- `POST /api/projects/{project_id}/use-sample-image` — Attach built-in sample exterior photo for offline demo.

## Building Regions & Masks
- `POST /api/projects/{project_id}/regions` — Create polygon region and generate PNG mask.
- `GET /api/projects/{project_id}/regions` — List regions for a project.
- `PUT /api/projects/{project_id}/regions/{region_id}` — Edit region coordinates, type, label, or confirmation; regenerates mask.
- `DELETE /api/projects/{project_id}/regions/{region_id}` — Delete region and remove mask file.
- `POST /api/projects/{project_id}/regions/assist-segment` — Click-assisted polygon suggestion (SAM when configured, else OpenCV GrabCut).

## Materials & Assignments
- `GET /api/materials` — List material catalogue (optional `?category=` filter).
- `POST /api/materials` — Create custom material with generated seamless texture swatch.
- `PUT /api/materials/{material_id}` — Update rates, coverage, or wastage (existing project snapshots remain intact).
- `DELETE /api/materials/{material_id}` — Delete unassigned material.
- `POST /api/projects/{project_id}/assignments` — Upsert region-to-material assignment with rate snapshot.
- `GET /api/projects/{project_id}/assignments` — List assignments (optional `?design_version=`).
- `DELETE /api/projects/{project_id}/assignments/{assignment_id}` — Remove assignment.
- `POST /api/projects/{project_id}/assignments/preset` — Apply one of 3 curated exterior design presets.

## Renovation Previews
- `POST /api/projects/{project_id}/redesign` — Generate preview (`mode: "mask_overlay"` or `"ai_inpainting"`).
- `GET /api/projects/{project_id}/redesigns` — List generated preview versions.

## Measurements & Estimation
- `POST /api/projects/{project_id}/measurements` — Save reference scale, user measurements, or auto-estimated dimensions with automatic opening subtraction.
- `GET /api/projects/{project_id}/measurements` — List saved region measurements.
- `POST /api/projects/{project_id}/estimation` — Calculate & store estimate (supports rate overrides).
- `GET /api/projects/{project_id}/estimation` — Retrieve latest saved estimate.
- `POST /api/estimation/calculate` — Standalone reusable quantity & cost calculator.

## PDF Report
- `GET /api/projects/{project_id}/report` — Generate and download the 5-page ReportLab PDF report.
