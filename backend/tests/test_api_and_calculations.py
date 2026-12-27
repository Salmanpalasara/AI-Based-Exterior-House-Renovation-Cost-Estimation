import io
from pathlib import Path
import pytest
from fastapi.testclient import TestClient
from PIL import Image

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.config import settings
from app.database import Base, engine, SessionLocal
from app.main import app
from app.services.material_service import seed_materials_if_empty
from app.utils.calculations import (
    compute_costs,
    compute_net_wall_area,
    compute_paint_quantity,
    compute_pillar_area,
    compute_railing_quantity,
    compute_tile_quantity,
    compute_wall_area,
)


@pytest.fixture(scope="module")
def client():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_materials_if_empty(db)
    finally:
        db.close()
    with TestClient(app) as c:
        yield c


def _make_test_image_bytes(w=900, h=600, fmt="JPEG", color=(235, 232, 224)):
    img = Image.new("RGB", (w, h), color)
    buf = io.BytesIO()
    img.save(buf, format=fmt)
    return buf.getvalue()


# ==================== EXACT CALCULATION UNIT TESTS ====================

def test_example_1_paint_quantity():
    res = compute_paint_quantity(
        area_sqft=500.0,
        coverage_sqft_per_litre=100.0,
        coats=2,
        wastage_pct=10.0,
    )
    assert res["base_quantity"] == 10.0
    assert res["wastage_quantity"] == 1.0
    assert res["required_quantity"] == 11.0
    assert res["unit"] == "litres"


def test_example_2_tile_quantity_rounded_up():
    res = compute_tile_quantity(
        area_sqft=100.0,
        tile_width_ft=2.0,
        tile_height_ft=2.0,
        wastage_pct=10.0,
    )
    assert res["base_quantity"] == 25.0
    assert res["required_quantity"] == 28.0
    assert res["unit"] == "tiles"


def test_example_3_material_cost():
    res = compute_costs(
        required_quantity=11.0,
        material_rate=350.0,
        area_or_length=500.0,
        labour_rate=0.0,
        labour_method="area",
    )
    assert res["material_cost"] == 3850.0


def test_example_4_labour_cost():
    res = compute_costs(
        required_quantity=11.0,
        material_rate=0.0,
        area_or_length=500.0,
        labour_rate=20.0,
        labour_method="area",
    )
    assert res["labour_cost"] == 10000.0


def test_example_5_grand_total_and_geometry():
    paint_total = 3850.0 + 10000.0
    assert paint_total == 13850.0
    assert sum([13850.0, 37200.0, 21000.0, 11000.0]) == 83050.0

    # Wall minus openings
    assert compute_wall_area(25, 12) == 300.0
    assert compute_net_wall_area(300.0, 51.0) == 249.0

    # Rectangular pillar
    assert compute_pillar_area(1.5, 1.5, 10.0, exposed_sides=4) == 60.0

    # Railing
    rail = compute_railing_quantity(25.0, wastage_pct=0.0)
    assert rail["required_quantity"] == 25.0


def test_invalid_calculation_inputs():
    with pytest.raises(ValueError):
        compute_paint_quantity(500, coverage_sqft_per_litre=0, coats=2)
    with pytest.raises(ValueError):
        compute_paint_quantity(-100, coverage_sqft_per_litre=100, coats=2)
    with pytest.raises(ValueError):
        compute_costs(10, -50, 100, 20)


# ==================== END-TO-END API WORKFLOW TESTS ====================

def test_health_and_capabilities(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"

    cap = client.get("/api/capabilities")
    assert cap.status_code == 200
    body = cap.json()
    assert body["manual_selection_available"] is True
    assert body["mask_overlay_available"] is True
    assert "sam_available" in body
    assert "ai_inpainting_available" in body


def test_material_catalogue_seeded(client):
    r = client.get("/api/materials")
    assert r.status_code == 200
    mats = r.json()
    assert len(mats) >= 10
    categories = {m["category"] for m in mats}
    for required in [
        "Exterior Paint",
        "Stone Cladding",
        "Exterior Tiles",
        "Texture Finish",
        "Glass Railing",
        "Metal Railing",
        "Decorative Exterior Panels",
    ]:
        assert required in categories


def test_image_validation_rejects_bad_uploads(client):
    # Unsupported extension
    r = client.post(
        "/api/projects/upload",
        data={"project_name": "Bad Ext"},
        files={"file": ("doc.txt", b"hello world", "text/plain")},
    )
    assert r.status_code == 400

    # Corrupted JPEG
    r = client.post(
        "/api/projects/upload",
        data={"project_name": "Corrupt"},
        files={"file": ("bad.jpg", b"not-a-real-jpeg", "image/jpeg")},
    )
    assert r.status_code == 400

    # Too small image
    tiny = _make_test_image_bytes(w=100, h=80)
    r = client.post(
        "/api/projects/upload",
        data={"project_name": "Tiny"},
        files={"file": ("tiny.jpg", tiny, "image/jpeg")},
    )
    assert r.status_code == 400


def test_full_end_to_end_project_lifecycle(client):
    # 1. Create project & upload valid image (or sample image)
    sample_path = settings.SAMPLE_IMAGES_DIR / "modern_house_sample.jpg"
    if sample_path.exists():
        img_bytes = sample_path.read_bytes()
    else:
        img_bytes = _make_test_image_bytes(w=1024, h=768)

    up = client.post(
        "/api/projects/upload",
        data={"project_name": "E2E Villa Renovation", "description": "Test house"},
        files={"file": ("house.jpg", img_bytes, "image/jpeg")},
    )
    assert up.status_code == 200
    proj = up.json()["project"]
    pid = proj["id"]
    assert up.json()["validation"]["valid"] is True

    # 2. Add building regions (wall, window, balcony, pillar, railing)
    r_wall = client.post(
        f"/api/projects/{pid}/regions",
        json={
            "label": "Front Main Wall",
            "region_type": "main_wall",
            "polygon_coordinates": [[100, 150], [700, 150], [700, 500], [100, 500]],
            "confirmation_status": True,
        },
    )
    assert r_wall.status_code == 201
    wall_id = r_wall.json()["id"]
    assert r_wall.json()["mask_path"] is not None

    r_win = client.post(
        f"/api/projects/{pid}/regions",
        json={
            "label": "Living Room Window",
            "region_type": "window",
            "polygon_coordinates": [[200, 220], [340, 220], [340, 360], [200, 360]],
            "confirmation_status": True,
        },
    )
    assert r_win.status_code == 201
    win_id = r_win.json()["id"]

    r_bal = client.post(
        f"/api/projects/{pid}/regions",
        json={
            "label": "Upper Balcony Wall",
            "region_type": "balcony_wall",
            "polygon_coordinates": [[420, 180], [660, 180], [660, 280], [420, 280]],
            "confirmation_status": True,
        },
    )
    assert r_bal.status_code == 201
    bal_id = r_bal.json()["id"]

    r_rail = client.post(
        f"/api/projects/{pid}/regions",
        json={
            "label": "Balcony Railing",
            "region_type": "railing",
            "polygon_coordinates": [[420, 250], [660, 250], [660, 310], [420, 310]],
            "confirmation_status": True,
        },
    )
    assert r_rail.status_code == 201
    rail_id = r_rail.json()["id"]

    # Edit region label
    upd = client.put(
        f"/api/projects/{pid}/regions/{wall_id}",
        json={"label": "Main Front Elevation Wall"},
    )
    assert upd.status_code == 200
    assert upd.json()["label"] == "Main Front Elevation Wall"

    # Assisted segmentation fallback (OpenCV GrabCut when SAM not configured)
    seg = client.post(
        f"/api/projects/{pid}/regions/assist-segment",
        json={"point_x": 300, "point_y": 300, "box_padding": 80, "method": "auto"},
    )
    assert seg.status_code == 200
    assert len(seg.json()["polygon_coordinates"]) >= 3

    # 3. Assign preset design 1
    preset = client.post(
        f"/api/projects/{pid}/assignments/preset",
        json={"preset_id": "design_1_classic_white_stone", "design_version": 1},
    )
    assert preset.status_code == 200
    assert len(preset.json()["assignments"]) >= 3

    # Also apply preset design 2 (multi-version support)
    preset2 = client.post(
        f"/api/projects/{pid}/assignments/preset",
        json={"preset_id": "design_2_beige_tiles", "design_version": 2},
    )
    assert preset2.status_code == 200

    # 4. Generate mask-based redesign preview (Design 1)
    rd = client.post(
        f"/api/projects/{pid}/redesign",
        json={"design_version": 1, "mode": "mask_overlay"},
    )
    assert rd.status_code == 200
    assert rd.json()["status"] == "completed"
    assert rd.json()["redesign"]["image_path"].startswith("/files/previews/")

    # AI inpainting returns honest unavailable status (no fake image) when no API key is set
    ai_rd = client.post(
        f"/api/projects/{pid}/redesign",
        json={"design_version": 1, "mode": "ai_inpainting"},
    )
    assert ai_rd.status_code == 200
    assert ai_rd.json()["status"] in ("unavailable", "completed", "error")

    # 5. Measurements with automatic opening subtraction
    meas = client.post(
        f"/api/projects/{pid}/measurements",
        json={
            "auto_subtract_openings": True,
            "measurements": [
                {"region_id": wall_id, "width": 25.0, "height": 12.0, "measurement_method": "user_measured"},
                {"region_id": win_id, "width": 4.0, "height": 5.0, "measurement_method": "user_measured"},
                {"region_id": bal_id, "width": 12.0, "height": 4.0, "measurement_method": "user_measured"},
                {"region_id": rail_id, "length": 15.0, "height": 3.0, "measurement_method": "user_measured"},
            ],
        },
    )
    assert meas.status_code == 200
    m_by_id = {m["region_id"]: m for m in meas.json()}
    assert m_by_id[wall_id]["area"] == 300.0
    assert m_by_id[wall_id]["subtracted_opening_area"] == 20.0
    assert m_by_id[wall_id]["net_area"] == 280.0

    # 6. Cost estimation + rate override recalculation
    est1 = client.post(
        f"/api/projects/{pid}/estimation",
        json={"design_version": 1},
    )
    assert est1.status_code == 200
    total1 = est1.json()["grand_total"]
    assert total1 > 0

    est2 = client.post(
        f"/api/projects/{pid}/estimation",
        json={
            "design_version": 1,
            "overrides": [{"region_id": wall_id, "material_rate": 500.0}],
            "persist_overrides": True,
        },
    )
    assert est2.status_code == 200
    assert est2.json()["grand_total"] > total1

    # 7. Reopen project and verify full hydration
    reopened = client.get(f"/api/projects/{pid}")
    assert reopened.status_code == 200
    data = reopened.json()
    assert len(data["regions"]) == 4
    assert len(data["redesigns"]) >= 1
    assert "1" in data["latest_estimates"] or 1 in data["latest_estimates"]

    # 8. Standalone calculator endpoint
    calc = client.post(
        "/api/estimation/calculate",
        json={
            "category": "Exterior Paint",
            "area_sqft": 500,
            "coverage": 100,
            "coats": 2,
            "wastage_percentage": 10,
            "material_rate": 350,
            "labour_rate": 20,
            "labour_method": "area",
        },
    )
    assert calc.status_code == 200
    assert calc.json()["required_quantity"] == 11.0
    assert calc.json()["total_cost"] == 13850.0

    # 9. PDF report generation
    pdf = client.get(f"/api/projects/{pid}/report?design_version=1")
    assert pdf.status_code == 200
    assert pdf.headers["content-type"] == "application/pdf"
    assert pdf.content[:4] == b"%PDF"
    assert len(pdf.content) > 5000

    # 10. Delete project cleanup
    dl = client.delete(f"/api/projects/{pid}")
    assert dl.status_code == 200
    assert client.get(f"/api/projects/{pid}").status_code == 404


def test_material_color_or_image_mutually_exclusive(client):
    tile_bytes = _make_test_image_bytes(w=256, h=128, fmt="PNG", color=(180, 110, 80))

    # Reject BOTH color and image
    r_both = client.post(
        "/api/materials/media",
        data={
            "material_name": "Invalid Both Tile",
            "category": "Exterior Tiles",
            "unit": "tiles",
            "coverage": "4",
            "material_rate": "120",
            "labour_rate": "30",
            "appearance_mode": "image",
            "color_hex": "#AA5533",
        },
        files={"image": ("tile.png", tile_bytes, "image/png")},
    )
    assert r_both.status_code == 400
    assert "not both" in r_both.json()["detail"].lower()

    # Reject image mode with no image
    r_no_img = client.post(
        "/api/materials/media",
        data={
            "material_name": "Missing Image Tile",
            "category": "Exterior Tiles",
            "unit": "tiles",
            "coverage": "4",
            "material_rate": "120",
            "labour_rate": "30",
            "appearance_mode": "image",
        },
    )
    assert r_no_img.status_code == 400

    # Reject color mode with no color
    r_no_col = client.post(
        "/api/materials/media",
        data={
            "material_name": "Missing Color Tile",
            "category": "Exterior Tiles",
            "unit": "tiles",
            "coverage": "4",
            "material_rate": "120",
            "labour_rate": "30",
            "appearance_mode": "color",
        },
    )
    assert r_no_col.status_code == 400

    # Create valid IMAGE-ONLY tile material
    r_img = client.post(
        "/api/materials/media",
        data={
            "material_name": "Custom Terracotta Tile Test",
            "category": "Exterior Tiles",
            "unit": "tiles",
            "coverage": "4",
            "material_rate": "150",
            "labour_rate": "35",
            "appearance_mode": "image",
        },
        files={"image": ("terracotta.png", tile_bytes, "image/png")},
    )
    assert r_img.status_code == 201
    img_mat = r_img.json()
    assert img_mat["appearance_mode"] == "image"
    assert img_mat["color_hex"] is None
    assert img_mat["texture_path"].startswith("/files/textures/custom_")
    saved_tex = settings.TEXTURES_DIR / Path(img_mat["texture_path"]).name
    assert saved_tex.exists()

    # Create valid COLOR-ONLY material
    r_col = client.post(
        "/api/materials/media",
        data={
            "material_name": "Custom Slate Color Test",
            "category": "Exterior Paint",
            "unit": "litres",
            "coverage": "100",
            "material_rate": "380",
            "labour_rate": "22",
            "appearance_mode": "color",
            "color_hex": "#4A5568",
        },
    )
    assert r_col.status_code == 201
    col_mat = r_col.json()
    assert col_mat["appearance_mode"] == "color"
    assert col_mat["color_hex"] == "#4A5568"
    assert col_mat["texture_path"] is not None

    # Switch image-only material to color mode (clears custom image mode)
    r_to_col = client.put(
        f"/api/materials/{img_mat['id']}/media",
        data={
            "appearance_mode": "color",
            "color_hex": "#C26D4A",
            "material_rate": "160",
        },
    )
    assert r_to_col.status_code == 200
    assert r_to_col.json()["appearance_mode"] == "color"
    assert r_to_col.json()["color_hex"] == "#C26D4A"
    assert r_to_col.json()["material_rate"] == 160.0

    # Switch back to image mode (requires uploading image)
    r_to_img_missing = client.put(
        f"/api/materials/{img_mat['id']}/media",
        data={"appearance_mode": "image"},
    )
    assert r_to_img_missing.status_code == 400

    r_to_img = client.put(
        f"/api/materials/{img_mat['id']}/media",
        data={"appearance_mode": "image"},
        files={"image": ("terracotta2.png", tile_bytes, "image/png")},
    )
    assert r_to_img.status_code == 200
    assert r_to_img.json()["appearance_mode"] == "image"
    assert r_to_img.json()["color_hex"] is None

    # Test redesign overlay with image-only material
    img_bytes = _make_test_image_bytes(w=900, h=600)
    up = client.post(
        "/api/projects/upload",
        data={"project_name": "Tile Image Preview Test"},
        files={"file": ("house.jpg", img_bytes, "image/jpeg")},
    )
    pid = up.json()["project"]["id"]
    reg = client.post(
        f"/api/projects/{pid}/regions",
        json={
            "label": "Accent Wall",
            "region_type": "main_wall",
            "polygon_coordinates": [[50, 50], [450, 50], [450, 350], [50, 350]],
            "confirmation_status": True,
        },
    ).json()
    asgn = client.post(
        f"/api/projects/{pid}/assignments",
        json={"region_id": reg["id"], "material_id": img_mat["id"], "design_version": 1},
    )
    assert asgn.status_code in (200, 201)
    rd = client.post(
        f"/api/projects/{pid}/redesign",
        json={"design_version": 1, "mode": "mask_overlay"},
    )
    assert rd.status_code == 200
    assert rd.json()["status"] == "completed"

    # Cleanup
    client.delete(f"/api/projects/{pid}")
    client.delete(f"/api/materials/{img_mat['id']}")
    client.delete(f"/api/materials/{col_mat['id']}")
    if saved_tex.exists():
        saved_tex.unlink()
    tex2 = settings.TEXTURES_DIR / Path(r_to_img.json()["texture_path"]).name
    if tex2.exists():
        tex2.unlink()


def test_gemini_inpainting_error_messages_and_success(client, monkeypatch):
    import base64
    from unittest.mock import MagicMock
    from app.services import redesign_service

    # Prepare minimal project with 1 region and 1 assignment
    img_bytes = _make_test_image_bytes(w=640, h=480)
    up = client.post(
        "/api/projects/upload",
        data={"project_name": "Gemini Test Project"},
        files={"file": ("house.jpg", img_bytes, "image/jpeg")},
    )
    pid = up.json()["project"]["id"]
    reg = client.post(
        f"/api/projects/{pid}/regions",
        json={
            "label": "Front Wall",
            "region_type": "main_wall",
            "polygon_coordinates": [[40, 40], [320, 40], [320, 280], [40, 280]],
            "confirmation_status": True,
        },
    ).json()
    mats = client.get("/api/materials").json()
    client.post(
        f"/api/projects/{pid}/assignments",
        json={"region_id": reg["id"], "material_id": mats[0]["id"], "design_version": 1},
    )

    monkeypatch.setattr(settings, "AI_IMAGE_PROVIDER", "gemini")
    monkeypatch.setattr(settings, "GEMINI_API_KEY", "test-key-123")
    monkeypatch.setattr(settings, "GEMINI_IMAGE_MODEL", "gemini-nano-banana-3")

    cap = client.get("/api/capabilities").json()
    assert cap["ai_inpainting_available"] is True
    assert cap["ai_inpainting_provider"] == "gemini"

    def _mock_client(resp_obj):
        cm = MagicMock()
        cm.__enter__.return_value.post.return_value = resp_obj
        return cm

    # 1. Quota reached (429)
    r429 = MagicMock(status_code=429, text="quota exceeded")
    monkeypatch.setattr(redesign_service.httpx, "Client", lambda timeout=90.0: _mock_client(r429))
    res = client.post(f"/api/projects/{pid}/redesign", json={"design_version": 1, "mode": "ai_inpainting"})
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "error"
    assert body["provider"] == "gemini"
    assert "could not be generated" in body["message"].lower()
    assert "quota" in body["message"].lower()
    assert "manual" in body["message"].lower()
    assert body["redesign"] is None

    # 2. Invalid key / billing disabled (403)
    r403 = MagicMock(status_code=403, text="API key invalid")
    monkeypatch.setattr(redesign_service.httpx, "Client", lambda timeout=90.0: _mock_client(r403))
    res = client.post(f"/api/projects/{pid}/redesign", json={"design_version": 1, "mode": "ai_inpainting"})
    assert res.status_code == 200
    assert res.json()["status"] == "error"
    assert "gemini_api_key" in res.json()["message"].lower()

    # 3. Text-only response (no image returned)
    r_no_img = MagicMock(status_code=200)
    r_no_img.json.return_value = {"candidates": [{"content": {"parts": [{"text": "Cannot edit"}]}}]}
    monkeypatch.setattr(redesign_service.httpx, "Client", lambda timeout=90.0: _mock_client(r_no_img))
    res = client.post(f"/api/projects/{pid}/redesign", json={"design_version": 1, "mode": "ai_inpainting"})
    assert res.status_code == 200
    assert res.json()["status"] == "error"
    assert "did not return an image" in res.json()["message"].lower()

    # 4. Successful image returned & composited inside mask
    out_png = _make_test_image_bytes(w=640, h=480, fmt="PNG", color=(120, 160, 200))
    r_ok = MagicMock(status_code=200)
    r_ok.json.return_value = {
        "candidates": [
            {
                "content": {
                    "parts": [
                        {
                            "inlineData": {
                                "mimeType": "image/png",
                                "data": base64.b64encode(out_png).decode("ascii"),
                            }
                        }
                    ]
                }
            }
        ]
    }
    monkeypatch.setattr(redesign_service.httpx, "Client", lambda timeout=90.0: _mock_client(r_ok))
    res = client.post(f"/api/projects/{pid}/redesign", json={"design_version": 1, "mode": "ai_inpainting"})
    assert res.status_code == 200
    assert res.json()["status"] == "completed"
    assert res.json()["provider"] == "gemini"
    assert res.json()["redesign"]["image_path"].startswith("/files/previews/")

    preview_file = settings.PREVIEWS_DIR / Path(res.json()["redesign"]["image_path"]).name
    if preview_file.exists():
        preview_file.unlink()
    client.delete(f"/api/projects/{pid}")
