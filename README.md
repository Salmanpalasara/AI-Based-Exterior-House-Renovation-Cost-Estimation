# AI-Based Exterior House Renovation & Cost Estimation System

A complete, end-to-end web application that helps homeowners upload a photograph of their house exterior, identify building sections, apply renovation materials, preview redesigned facades, estimate surface areas and material quantities transparently, calculate editable renovation costs, save/reopen projects, and download a 5-page contractor-ready PDF report.

## Problem Statement

Homeowners planning exterior renovations struggle to visualize how combinations of paint, stone cladding, tiles, textures, railings, and decorative panels will look on their own house — and have no transparent way to approximate required material quantities, wastage, and labour costs before engaging contractors.

## Key Features

- **Project Management & Persistence**: Create, rename, save, reopen, and delete renovation projects backed by SQLite + SQLAlchemy (PostgreSQL-ready schema).
- **Strict Image Upload & Quality Validation**: Drag-and-drop JPG/JPEG/PNG uploads validated with Pillow and OpenCV for real format, integrity, file size, dimensions, sharpness (Laplacian variance), brightness, and contrast. Built-in sample house exterior photograph included for offline demonstrations.
- **Interactive Region Selection (React-Konva)**: Draw polygons manually, select/move individual vertices, change component labels/types (main walls, balcony walls, windows, doors, pillars, parapet walls, railings, gates, roof edges, decorative panels), confirm boundaries, and persist binary PNG masks.
- **Optional AI-Assisted Segmentation**: Integrates pretrained **SAM (Segment Anything Model)** when `SAM_CHECKPOINT_PATH` is configured, and gracefully falls back to local **OpenCV GrabCut** click-assisted suggestions (explicitly labeled as non-AI CV fallback).
- **Configurable Material Catalogue (7 Categories)**: Exterior Paint, Stone Cladding, Exterior Tiles, Texture Finish, Glass Railing, Metal Railing, and Decorative Exterior Panels — with procedural seamless texture previews, editable sample rates, coverage, coats, and wastage %.
- **Multi-Version Design Presets**: Apply 3 curated one-click design combinations (Classic White & Stone, Warm Beige & Tiles, Modern Grey & Timber Panels) or customize individual sections with rate snapshots preserved per saved estimate.
- **Renovation Visualization**:
  - **Approach A (Active MVP)**: OpenCV/Pillow luminance-preserving mask-based material overlay preserving shadows, highlights, window openings, and untouched pixels.
  - **Approach B (Optional AI)**: OpenAI image editing / Replicate inpainting integration with geometry-preserving prompts. Returns an honest status when no API key is configured — never fakes an AI image.
  - Interactive **Before/After Slider** and **Side-by-Side** comparison views.
- **Transparent Area & Cost Estimation**:
  - Reference-dimension pixel scale helper (e.g., door width `3 ft ÷ 120 px = 0.025 ft/px`).
  - Automatic window/door opening subtraction (without double counting) and exposed-perimeter pillar formula.
  - Confidence badges (`User measured`, `Reference-based estimate`, `Assumption-based estimate`, `Manual correction`).
  - Editable material rate, labour rate, labour method (`area` or `quantity`), coverage, coats, and wastage % with instant backend recalculation.
  - Standalone Quick Calculator (`POST /api/estimation/calculate`).
- **5-Page ReportLab PDF Report**: Downloadable PDF matching exact application calculations — Project Overview & original photo, Redesigned Preview & before/after comparison, Area & Quantity Estimation with formulas, Cost Estimation table + bar chart, and Assumptions & Limitations.

## Technology Stack

| Layer | Technologies |
|---|---|
| Frontend | React 18, Vite, Tailwind CSS, React Router, Axios, React-Konva, Lucide React, React Dropzone |
| Backend | Python 3.11+, FastAPI, Pydantic v2, SQLAlchemy 2.0, Uvicorn |
| Image Processing & AI | OpenCV, Pillow, NumPy, optional SAM & OpenAI/Replicate APIs |
| Database | SQLite (PostgreSQL-compatible SQLAlchemy ORM) |
| PDF Generation | ReportLab |
| Testing | Pytest + FastAPI TestClient |

## Quick Start

### 1. Backend Setup

```bash
cd exterior-renovation-system/backend

# Create virtual environment (or use the pre-created .venv)
python -m venv .venv

# Windows PowerShell
.\.venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Copy environment template (optional for AI keys)
copy .env.example .env

# Run FastAPI server
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

- API Base URL: `http://127.0.0.1:8000`
- Interactive Swagger UI: `http://127.0.0.1:8000/docs`

### 2. Frontend Setup

```bash
cd exterior-renovation-system/frontend

npm install
npm run dev
```

- Web App URL: `http://localhost:5173` (Vite automatically proxies `/api` and `/files` to `http://127.0.0.1:8000`).

### 3. Run Automated Backend Tests

```bash
cd exterior-renovation-system/backend
.\.venv\Scripts\pytest.exe -v
```

## Environment Variables (`backend/.env`)

See [`backend/.env.example`](backend/.env.example):

| Variable | Default | Purpose |
|---|---|---|
| `DATABASE_URL` | `sqlite:///./renovation.db` | Database connection URI |
| `MAX_UPLOAD_MB` | `15` | Max uploaded photo size |
| `AI_IMAGE_PROVIDER` | `none` | Optional: `none`, `openai`, or `replicate` |
| `OPENAI_API_KEY` | *(empty)* | Required only for OpenAI masked image editing |
| `REPLICATE_API_TOKEN` | *(empty)* | Required only for Replicate SDXL inpainting |
| `SAM_CHECKPOINT_PATH` | *(empty)* | Optional path to local SAM `.pth` checkpoint |
| `SAM_MODEL_TYPE` | `vit_b` | SAM architecture (`vit_b`, `vit_l`, `vit_h`) |

## Demonstration Flow (Evaluator Walkthrough)

1. Open `http://localhost:5173` and click **Create New Project**.
2. Enter a project name and click **Use Sample Photo** (or upload your own house JPG/PNG).
3. Inspect the backend image validation metrics (format, dimensions, sharpness, brightness, quality rating).
4. Outline the Main Wall, Window, Balcony Wall, Pillars, and Railing (manually or via Click-Assist Boundary).
5. Apply **Design 1: Classic White & Stone** (or mix and match materials across all 7 categories).
6. Click **Generate Redesign Preview** and drag the Before/After comparison slider.
7. Go to **Measure & Estimate**, calibrate a reference dimension (or type measurements), click **Save & Calculate Cost**, then edit a material rate and click **Recalculate Estimate**.
8. Open **PDF Report** and click **Download Complete PDF Report**.

## Documentation Index

- [Architecture](documentation/architecture.md)
- [Application Workflow](documentation/workflow.md)
- [Estimation Methodology](documentation/estimation_methodology.md)
- [Assumptions & Limitations](documentation/limitations.md)
- [API Documentation](documentation/api_documentation.md)

## Disclaimer

All surface estimates derived from single 2D photographs are approximate due to perspective distortion and hidden depths. All default material/labour prices are editable sample rates in INR (₹). Generated previews are visual approximations for planning — not construction-ready drawings or legally binding quotations.
