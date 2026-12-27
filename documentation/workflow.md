# End-to-End Application Workflow

1. **Dashboard (`/`)**: View saved renovation projects, status badges, latest estimates, rename/delete projects, or create a new project.
2. **Create Project & Upload Image (`/projects/new`, `/projects/:id/upload`)**:
   - Enter project name and optional description.
   - Upload JPG/JPEG/PNG (drag-and-drop or browse) **or** click **Use Sample Photo**.
   - Backend validates format, size (≤ 15 MB), integrity, dimensions, sharpness, brightness, and contrast.
3. **Building Region Identification (`/projects/:id/regions`)**:
   - Draw polygons directly on the photograph using React-Konva.
   - Optional **Click-Assist Boundary**: invokes pretrained SAM if configured, otherwise runs local OpenCV GrabCut fallback (clearly labeled).
   - Select any region to drag vertex handles, rename, change building component type, set exposed pillar sides, confirm boundary, or delete.
   - Every save generates and persists a binary PNG mask on disk.
4. **Material Catalogue & Design Versions (`/projects/:id/materials`)**:
   - Switch between Design 1, Design 2, Design 3 (or create custom versions).
   - Apply one-click curated presets or assign individual materials from 7 categories to specific regions.
5. **Renovation Preview & Comparison (`/projects/:id/preview`)**:
   - Generate **Approach A** (OpenCV/Pillow luminance-preserving mask overlay) with configurable blend strength.
   - Optionally invoke **Approach B** (AI image-to-image/inpainting API). If unconfigured, displays an honest setup notice and the generated geometry-preserving prompt.
   - Compare Before & After using the interactive draggable slider or Side-by-Side view.
6. **Area Estimation & Cost Breakdown (`/projects/:id/estimate`)**:
   - Supply a reference dimension (e.g., door width 3 ft ÷ 120 px = 0.025 ft/px) or enter tape-measured dimensions directly.
   - Automatically subtract overlapping windows and doors without double counting.
   - Review confidence badges (`User measured`, `Reference-based estimate`, `Assumption-based estimate`, `Manual correction`).
   - Edit material rate, labour rate, labour method (`area`/`quantity`), coverage, coats, or wastage % and recalculate instantly via backend API.
7. **Report Export (`/projects/:id/report`)**:
   - Review exact cost summary and download the 5-page ReportLab PDF containing original photo, redesigned preview, material summary, areas/quantities, cost breakdown chart, and limitations disclaimer.
