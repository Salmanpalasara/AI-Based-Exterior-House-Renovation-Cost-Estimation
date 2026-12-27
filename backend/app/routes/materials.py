from typing import Optional
from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.material import Material
from app.schemas.material import MaterialCreate, MaterialResponse, MaterialUpdate
from app.services.material_service import (
    create_material,
    list_materials,
    update_material,
    validate_and_save_material_image,
    validate_hex_color,
)

router = APIRouter(prefix="/api/materials", tags=["Materials Catalogue"])


def _has_uploaded_file(image: Optional[UploadFile]) -> bool:
    return image is not None and bool((image.filename or "").strip())


def _parse_optional_float(raw: Optional[str], field_name: str) -> Optional[float]:
    if raw is None or not str(raw).strip():
        return None
    try:
        return float(raw)
    except ValueError as exc:
        raise HTTPException(
            status_code=400, detail=f"Invalid number for '{field_name}'."
        ) from exc


@router.get("", response_model=list[MaterialResponse])
def get_materials(
    category: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    return list_materials(db, category=category)


@router.post("", response_model=MaterialResponse, status_code=status.HTTP_201_CREATED)
def add_material(payload: MaterialCreate, db: Session = Depends(get_db)):
    exists = db.query(Material).filter(Material.material_name == payload.material_name).first()
    if exists:
        raise HTTPException(
            status_code=400,
            detail=f"A material named '{payload.material_name}' already exists.",
        )
    try:
        if not validate_hex_color(payload.color_hex):
            raise ValueError("Please provide a valid swatch color hex code.")
        return create_material(db, payload)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/media", response_model=MaterialResponse, status_code=status.HTTP_201_CREATED)
async def add_material_with_media(
    material_name: str = Form(...),
    category: str = Form(...),
    unit: str = Form(...),
    coverage: float = Form(...),
    material_rate: float = Form(...),
    labour_rate: float = Form(...),
    appearance_mode: str = Form(...),  # 'color' or 'image' (mutually exclusive)
    description: Optional[str] = Form(default=None),
    default_coats: int = Form(default=1),
    tile_width_ft: Optional[str] = Form(default=None),
    tile_height_ft: Optional[str] = Form(default=None),
    labour_method: str = Form(default="area"),
    wastage_percentage: float = Form(default=10.0),
    is_sample_rate: bool = Form(default=False),
    color_hex: Optional[str] = Form(default=None),
    image: Optional[UploadFile] = File(default=None),
    db: Session = Depends(get_db),
):
    name = material_name.strip()
    if not name:
        raise HTTPException(status_code=400, detail="Material name is required.")

    exists = db.query(Material).filter(Material.material_name == name).first()
    if exists:
        raise HTTPException(
            status_code=400,
            detail=f"A material named '{name}' already exists.",
        )

    mode = appearance_mode.strip().lower()
    if mode not in {"color", "image"}:
        raise HTTPException(
            status_code=400, detail="appearance_mode must be 'color' or 'image'."
        )

    has_color = bool((color_hex or "").strip())
    has_image = _has_uploaded_file(image)
    if has_color and has_image:
        raise HTTPException(
            status_code=400, detail="Choose either a color or an image, not both."
        )

    validated_color: Optional[str] = None
    saved_texture_path: Optional[str] = None
    try:
        if mode == "image":
            if has_color:
                raise HTTPException(
                    status_code=400, detail="Choose either a color or an image, not both."
                )
            if not has_image:
                raise HTTPException(
                    status_code=400, detail="Please upload a material image."
                )
            saved_texture_path = await validate_and_save_material_image(name, image)
        else:
            if has_image:
                raise HTTPException(
                    status_code=400, detail="Choose either a color or an image, not both."
                )
            validated_color = validate_hex_color(color_hex)
            if not validated_color:
                raise HTTPException(
                    status_code=400, detail="Please select a swatch color."
                )

        payload = MaterialCreate(
            material_name=name,
            category=category.strip(),
            description=description.strip() if description and description.strip() else None,
            unit=unit.strip(),
            coverage=coverage,
            default_coats=default_coats,
            tile_width_ft=_parse_optional_float(tile_width_ft, "tile_width_ft"),
            tile_height_ft=_parse_optional_float(tile_height_ft, "tile_height_ft"),
            material_rate=material_rate,
            labour_rate=labour_rate,
            labour_method=labour_method,
            wastage_percentage=wastage_percentage,
            color_hex=validated_color,
            is_sample_rate=is_sample_rate,
        )
    except ValidationError as exc:
        raise HTTPException(status_code=400, detail=exc.errors()) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return create_material(db, payload, custom_texture_path=saved_texture_path)


@router.put("/{material_id}", response_model=MaterialResponse)
def edit_material(
    material_id: int, payload: MaterialUpdate, db: Session = Depends(get_db)
):
    mat = db.query(Material).filter(Material.id == material_id).first()
    if not mat:
        raise HTTPException(status_code=404, detail="Material not found.")
    try:
        return update_material(db, mat, payload)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.put("/{material_id}/media", response_model=MaterialResponse)
async def edit_material_with_media(
    material_id: int,
    appearance_mode: str = Form(...),  # 'color' or 'image' (mutually exclusive)
    material_name: Optional[str] = Form(default=None),
    category: Optional[str] = Form(default=None),
    description: Optional[str] = Form(default=None),
    unit: Optional[str] = Form(default=None),
    coverage: Optional[str] = Form(default=None),
    default_coats: Optional[str] = Form(default=None),
    tile_width_ft: Optional[str] = Form(default=None),
    tile_height_ft: Optional[str] = Form(default=None),
    material_rate: Optional[str] = Form(default=None),
    labour_rate: Optional[str] = Form(default=None),
    labour_method: Optional[str] = Form(default=None),
    wastage_percentage: Optional[str] = Form(default=None),
    is_sample_rate: Optional[bool] = Form(default=None),
    color_hex: Optional[str] = Form(default=None),
    image: Optional[UploadFile] = File(default=None),
    db: Session = Depends(get_db),
):
    mat = db.query(Material).filter(Material.id == material_id).first()
    if not mat:
        raise HTTPException(status_code=404, detail="Material not found.")

    mode = appearance_mode.strip().lower()
    if mode not in {"color", "image"}:
        raise HTTPException(
            status_code=400, detail="appearance_mode must be 'color' or 'image'."
        )

    has_color = bool((color_hex or "").strip())
    has_image = _has_uploaded_file(image)
    if has_color and has_image:
        raise HTTPException(
            status_code=400, detail="Choose either a color or an image, not both."
        )

    new_name = material_name.strip() if material_name and material_name.strip() else mat.material_name
    if new_name != mat.material_name:
        clash = db.query(Material).filter(Material.material_name == new_name, Material.id != mat.id).first()
        if clash:
            raise HTTPException(
                status_code=400,
                detail=f"A material named '{new_name}' already exists.",
            )

    update_fields: dict = {}
    if material_name is not None and material_name.strip():
        update_fields["material_name"] = new_name
    if category is not None and category.strip():
        update_fields["category"] = category.strip()
    if description is not None:
        update_fields["description"] = description.strip() or None
    if unit is not None and unit.strip():
        update_fields["unit"] = unit.strip()
    if coverage is not None and coverage.strip():
        update_fields["coverage"] = _parse_optional_float(coverage, "coverage")
    if default_coats is not None and default_coats.strip():
        try:
            update_fields["default_coats"] = int(default_coats)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail="Invalid number for 'default_coats'.") from exc
    if tile_width_ft is not None:
        update_fields["tile_width_ft"] = _parse_optional_float(tile_width_ft, "tile_width_ft")
    if tile_height_ft is not None:
        update_fields["tile_height_ft"] = _parse_optional_float(tile_height_ft, "tile_height_ft")
    if material_rate is not None and material_rate.strip():
        update_fields["material_rate"] = _parse_optional_float(material_rate, "material_rate")
    if labour_rate is not None and labour_rate.strip():
        update_fields["labour_rate"] = _parse_optional_float(labour_rate, "labour_rate")
    if labour_method is not None and labour_method.strip():
        lm = labour_method.strip().lower()
        if lm not in {"area", "quantity"}:
            raise HTTPException(status_code=400, detail="labour_method must be 'area' or 'quantity'.")
        update_fields["labour_method"] = lm
    if wastage_percentage is not None and wastage_percentage.strip():
        update_fields["wastage_percentage"] = _parse_optional_float(
            wastage_percentage, "wastage_percentage"
        )
    if is_sample_rate is not None:
        update_fields["is_sample_rate"] = is_sample_rate

    saved_texture_path: Optional[str] = None
    try:
        if mode == "image":
            if has_color:
                raise HTTPException(
                    status_code=400, detail="Choose either a color or an image, not both."
                )
            if has_image:
                saved_texture_path = await validate_and_save_material_image(new_name, image)
            elif mat.appearance_mode != "image":
                raise HTTPException(
                    status_code=400,
                    detail="Please upload an image when switching to Image mode.",
                )
            update_fields["color_hex"] = None
        else:
            if has_image:
                raise HTTPException(
                    status_code=400, detail="Choose either a color or an image, not both."
                )
            validated_color = validate_hex_color(color_hex)
            if not validated_color:
                raise HTTPException(
                    status_code=400, detail="Please select a swatch color."
                )
            update_fields["color_hex"] = validated_color

        payload = MaterialUpdate(**update_fields)
    except ValidationError as exc:
        raise HTTPException(status_code=400, detail=exc.errors()) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return update_material(
        db,
        mat,
        payload,
        appearance_mode=mode,
        custom_texture_path=saved_texture_path,
    )


@router.delete("/{material_id}")
def delete_material(material_id: int, db: Session = Depends(get_db)):
    mat = db.query(Material).filter(Material.id == material_id).first()
    if not mat:
        raise HTTPException(status_code=404, detail="Material not found.")
    try:
        db.delete(mat)
        db.commit()
    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=400,
            detail="This material is currently assigned to a project and cannot be deleted.",
        )
    return {"message": f"Material #{material_id} deleted."}
