"""Seed one complete demonstration project using the real backend services."""
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from app.config import settings
from app.database import Base, SessionLocal, engine
from app.models.project import Project
from app.schemas.measurement import MeasurementBatchInput, MeasurementItemInput, ReferenceScaleInput
from app.schemas.region import RegionCreate
from app.services.cost_service import generate_project_estimate
from app.services.material_service import seed_materials_if_empty
from app.services.measurement_service import save_measurements_batch
from app.services.project_service import apply_preset_to_project
from app.services.redesign_service import generate_mask_overlay_redesign
from app.services.region_service import create_region
from app.services.report_service import generate_pdf_report
from app.utils.image_utils import compute_image_quality


def seed_demo():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_materials_if_empty(db)
        existing = db.query(Project).filter(Project.project_name == "Demo Modern Two-Story Villa").first()
        if existing:
            print(f"Demo project already exists (#{existing.id}).")
            return existing.id

        sample_src = settings.SAMPLE_IMAGES_DIR / "modern_house_sample.jpg"
        dest_name = "demo_modern_house.jpg"
        dest_path = settings.UPLOAD_DIR / dest_name
        shutil.copy2(sample_src, dest_path)
        quality = compute_image_quality(dest_path)

        project = Project(
            project_name="Demo Modern Two-Story Villa",
            description="Pre-loaded demonstration project showcasing regions, 3 design versions, mask overlay preview, measurements, cost estimate & 5-page PDF.",
            original_image_path=f"/files/uploads/{dest_name}",
            image_width=quality["width"],
            image_height=quality["height"],
            image_quality={
                "valid": True,
                "format": "JPEG",
                "file_size_bytes": dest_path.stat().st_size,
                "file_size_mb": round(dest_path.stat().st_size / (1024 * 1024), 2),
                **quality,
                "errors": [],
            },
            project_status="image_uploaded",
        )
        db.add(project)
        db.commit()
        db.refresh(project)

        # Accurate coordinates on 1152 x 864 front elevation
        # Parapet wall across top
        parapet = create_region(db, project, RegionCreate(
            label="Upper Parapet Wall",
            region_type="parapet_wall",
            polygon_coordinates=[[84, 159], [1068, 159], [1068, 224], [84, 224]],
            confirmation_status=True,
        ))
        # Left upper & lower wall
        left_wall = create_region(db, project, RegionCreate(
            label="Left Wing Main Wall",
            region_type="main_wall",
            polygon_coordinates=[[85, 255], [375, 255], [375, 675], [85, 675]],
            confirmation_status=True,
        ))
        # Right upper & lower wall
        right_wall = create_region(db, project, RegionCreate(
            label="Right Wing Main Wall",
            region_type="main_wall",
            polygon_coordinates=[[792, 255], [1065, 255], [1065, 675], [792, 675]],
            confirmation_status=True,
        ))
        # Balcony recessed accent wall (upper center)
        balcony_wall = create_region(db, project, RegionCreate(
            label="Balcony Feature Wall",
            region_type="balcony_wall",
            polygon_coordinates=[[375, 255], [792, 255], [792, 430], [375, 430]],
            confirmation_status=True,
        ))
        # Left & right prominent porch pillars
        left_pillar = create_region(db, project, RegionCreate(
            label="Left Porch Pillar",
            region_type="pillar",
            polygon_coordinates=[[379, 492], [417, 492], [417, 725], [379, 725]],
            exposed_sides=3,
            confirmation_status=True,
        ))
        right_pillar = create_region(db, project, RegionCreate(
            label="Right Porch Pillar",
            region_type="pillar",
            polygon_coordinates=[[742, 492], [782, 492], [782, 725], [742, 725]],
            exposed_sides=3,
            confirmation_status=True,
        ))
        # Upper balcony glass railing
        railing = create_region(db, project, RegionCreate(
            label="First-Floor Balcony Railing",
            region_type="railing",
            polygon_coordinates=[[350, 355], [810, 355], [810, 428], [350, 428]],
            confirmation_status=True,
        ))
        # Major windows & entrance door (for clean opening subtraction & mask exclusion)
        win_ul = create_region(db, project, RegionCreate(
            label="Upper Left Window",
            region_type="window",
            polygon_coordinates=[[167, 307], [358, 307], [358, 405], [167, 405]],
            confirmation_status=True,
        ))
        win_ll = create_region(db, project, RegionCreate(
            label="Lower Left Window",
            region_type="window",
            polygon_coordinates=[[167, 533], [358, 533], [358, 652], [167, 652]],
            confirmation_status=True,
        ))
        win_ur = create_region(db, project, RegionCreate(
            label="Upper Right Window",
            region_type="window",
            polygon_coordinates=[[900, 307], [997, 307], [997, 405], [900, 405]],
            confirmation_status=True,
        ))
        win_ur_narrow = create_region(db, project, RegionCreate(
            label="Upper Right Stair Window",
            region_type="window",
            polygon_coordinates=[[793, 309], [842, 309], [842, 406], [793, 406]],
            confirmation_status=True,
        ))
        win_lr = create_region(db, project, RegionCreate(
            label="Lower Right Window",
            region_type="window",
            polygon_coordinates=[[900, 533], [997, 533], [997, 652], [900, 652]],
            confirmation_status=True,
        ))
        win_lr_narrow = create_region(db, project, RegionCreate(
            label="Lower Right Stair Window",
            region_type="window",
            polygon_coordinates=[[793, 535], [842, 535], [842, 622], [793, 622]],
            confirmation_status=True,
        ))
        win_bal = create_region(db, project, RegionCreate(
            label="Balcony Sliding Glass Door",
            region_type="window",
            polygon_coordinates=[[472, 310], [692, 310], [692, 425], [472, 425]],
            confirmation_status=True,
        ))
        door = create_region(db, project, RegionCreate(
            label="Main Entrance Door",
            region_type="door",
            polygon_coordinates=[[461, 533], [566, 533], [566, 686], [461, 686]],
            confirmation_status=True,
        ))

        # Apply all 3 design presets so evaluators can switch immediately
        apply_preset_to_project(db, project, "design_1_classic_white_stone", design_version=1)
        apply_preset_to_project(db, project, "design_2_beige_tiles", design_version=2)
        apply_preset_to_project(db, project, "design_3_grey_texture_panels", design_version=3)

        # Generate mask-based previews for Design 3 & Design 2 & Design 1
        rd2 = generate_mask_overlay_redesign(db, project, design_version=2, blend_strength=0.78)
        rd3 = generate_mask_overlay_redesign(db, project, design_version=3, blend_strength=0.78)
        rd1 = generate_mask_overlay_redesign(db, project, design_version=1, blend_strength=0.78)

        # Transparent reference-based measurements (entrance door 3.5 ft = 105 px)
        save_measurements_batch(db, project, MeasurementBatchInput(
            auto_subtract_openings=True,
            reference_scale=ReferenceScaleInput(
                reference_label="Main entrance door width (sample assumption)",
                actual_value_ft=3.5,
                pixel_length=105.0,
                orientation="horizontal",
                is_assumption=True,
            ),
            measurements=[
                MeasurementItemInput(region_id=parapet.id, width=33.0, height=2.5, measurement_method="reference_scale"),
                MeasurementItemInput(region_id=left_wall.id, width=10.5, height=18.0, measurement_method="reference_scale"),
                MeasurementItemInput(region_id=right_wall.id, width=10.5, height=18.0, measurement_method="reference_scale"),
                MeasurementItemInput(region_id=balcony_wall.id, width=14.0, height=6.5, measurement_method="reference_scale"),
                MeasurementItemInput(region_id=left_pillar.id, width=1.5, depth=1.5, height=10.0, exposed_sides=3, measurement_method="reference_scale"),
                MeasurementItemInput(region_id=right_pillar.id, width=1.5, depth=1.5, height=10.0, exposed_sides=3, measurement_method="reference_scale"),
                MeasurementItemInput(region_id=railing.id, length=16.0, height=3.0, measurement_method="reference_scale"),
                MeasurementItemInput(region_id=win_ul.id, width=6.0, height=4.0, measurement_method="assumption"),
                MeasurementItemInput(region_id=win_ll.id, width=6.0, height=4.5, measurement_method="assumption"),
                MeasurementItemInput(region_id=win_ur.id, width=3.5, height=4.0, measurement_method="assumption"),
                MeasurementItemInput(region_id=win_lr.id, width=3.5, height=4.5, measurement_method="assumption"),
                MeasurementItemInput(region_id=win_bal.id, width=7.5, height=6.0, measurement_method="assumption"),
                MeasurementItemInput(region_id=door.id, width=3.5, height=7.0, measurement_method="assumption"),
            ],
        ))

        # Generate stored estimates for all 3 designs
        est1 = generate_project_estimate(db, project, design_version=1)
        est2 = generate_project_estimate(db, project, design_version=2)
        est3 = generate_project_estimate(db, project, design_version=3)

        # Generate PDF report for Design 1
        pdf_path = generate_pdf_report(db, project, design_version=1)
        project.active_design_version = 1
        project.redesigned_image_path = rd1.image_path
        db.commit()

        print(f"Seeded Demo Project #{project.id}")
        print(f"Design 1 Total: Rs. {est1.grand_total:,.2f} | Preview: {rd1.image_path}")
        print(f"Design 2 Total: Rs. {est2.grand_total:,.2f} | Preview: {rd2.image_path}")
        print(f"Design 3 Total: Rs. {est3.grand_total:,.2f} | Preview: {rd3.image_path}")
        print(f"PDF Report: {pdf_path}")
        return project.id
    finally:
        db.close()


if __name__ == "__main__":
    seed_demo()
