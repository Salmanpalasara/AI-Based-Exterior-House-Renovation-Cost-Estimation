from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field, field_validator


class MaterialBase(BaseModel):
    material_name: str = Field(..., min_length=1, max_length=150)
    category: str = Field(..., min_length=1, max_length=80)
    description: Optional[str] = None
    unit: str = Field(..., min_length=1, max_length=40)
    coverage: float = Field(..., gt=0)
    default_coats: int = Field(default=1, ge=1, le=5)
    tile_width_ft: Optional[float] = Field(default=None, gt=0)
    tile_height_ft: Optional[float] = Field(default=None, gt=0)
    material_rate: float = Field(..., ge=0)
    labour_rate: float = Field(..., ge=0)
    labour_method: str = Field(default="area")
    wastage_percentage: float = Field(default=10.0, ge=0, le=50)
    color_hex: Optional[str] = Field(default="#E8DFD1", max_length=20)
    applicable_regions: Optional[list[str]] = None
    is_sample_rate: bool = True

    @field_validator("labour_method")
    @classmethod
    def check_labour_method(cls, v: str) -> str:
        v = v.strip().lower()
        if v not in {"area", "quantity"}:
            raise ValueError("labour_method must be 'area' or 'quantity'.")
        return v


class MaterialCreate(MaterialBase):
    pass


class MaterialUpdate(BaseModel):
    material_name: Optional[str] = Field(default=None, min_length=1, max_length=150)
    category: Optional[str] = Field(default=None, min_length=1, max_length=80)
    description: Optional[str] = None
    unit: Optional[str] = Field(default=None, min_length=1, max_length=40)
    coverage: Optional[float] = Field(default=None, gt=0)
    default_coats: Optional[int] = Field(default=None, ge=1, le=5)
    tile_width_ft: Optional[float] = Field(default=None, gt=0)
    tile_height_ft: Optional[float] = Field(default=None, gt=0)
    material_rate: Optional[float] = Field(default=None, ge=0)
    labour_rate: Optional[float] = Field(default=None, ge=0)
    labour_method: Optional[str] = None
    wastage_percentage: Optional[float] = Field(default=None, ge=0, le=50)
    color_hex: Optional[str] = None
    applicable_regions: Optional[list[str]] = None
    is_sample_rate: Optional[bool] = None


class MaterialResponse(MaterialBase):
    id: int
    color_hex: Optional[str] = Field(default=None, max_length=20)
    texture_path: Optional[str] = None
    appearance_mode: str = "color"
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class AssignmentCreate(BaseModel):
    region_id: int
    material_id: int
    design_version: int = Field(default=1, ge=1)
    design_name: Optional[str] = Field(default=None, max_length=120)
    selected_material_rate: Optional[float] = Field(default=None, ge=0)
    selected_coverage: Optional[float] = Field(default=None, gt=0)
    selected_labour_rate: Optional[float] = Field(default=None, ge=0)
    selected_labour_method: Optional[str] = None
    selected_wastage_percentage: Optional[float] = Field(default=None, ge=0, le=50)
    selected_coats: Optional[int] = Field(default=None, ge=1, le=5)
    selected_tile_width_ft: Optional[float] = Field(default=None, gt=0)
    selected_tile_height_ft: Optional[float] = Field(default=None, gt=0)


class AssignmentResponse(BaseModel):
    id: int
    project_id: int
    region_id: int
    material_id: int
    selected_material_rate: float
    selected_coverage: float
    selected_labour_rate: float
    selected_labour_method: str
    selected_wastage_percentage: float
    selected_coats: int
    selected_tile_width_ft: Optional[float] = None
    selected_tile_height_ft: Optional[float] = None
    design_version: int
    design_name: Optional[str] = None
    region_label: Optional[str] = None
    region_type: Optional[str] = None
    material_name: Optional[str] = None
    material_category: Optional[str] = None
    material_unit: Optional[str] = None
    material_color_hex: Optional[str] = None
    material_texture_path: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ApplyPresetRequest(BaseModel):
    preset_id: str
    design_version: int = Field(default=1, ge=1)
    design_name: Optional[str] = None


class RedesignRequest(BaseModel):
    design_version: int = Field(default=1, ge=1)
    mode: str = Field(default="mask_overlay")  # mask_overlay | ai_inpainting
    custom_prompt: Optional[str] = None
    blend_strength: float = Field(default=0.72, ge=0.2, le=1.0)
