from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, Field


class RateOverride(BaseModel):
    assignment_id: Optional[int] = None
    region_id: Optional[int] = None
    material_rate: Optional[float] = Field(default=None, ge=0)
    labour_rate: Optional[float] = Field(default=None, ge=0)
    labour_method: Optional[str] = None
    coverage: Optional[float] = Field(default=None, gt=0)
    wastage_percentage: Optional[float] = Field(default=None, ge=0, le=50)
    coats: Optional[int] = Field(default=None, ge=1, le=5)
    tile_width_ft: Optional[float] = Field(default=None, gt=0)
    tile_height_ft: Optional[float] = Field(default=None, gt=0)


class ProjectEstimationRequest(BaseModel):
    design_version: int = Field(default=1, ge=1)
    overrides: list[RateOverride] = Field(default_factory=list)
    persist_overrides: bool = True


class StandaloneCalculationRequest(BaseModel):
    category: str = Field(..., min_length=1)
    material_name: Optional[str] = "Custom Material"
    area_sqft: float = Field(default=0.0, ge=0)
    length_ft: float = Field(default=0.0, ge=0)
    coverage: float = Field(default=100.0, gt=0)
    coats: int = Field(default=1, ge=1, le=5)
    wastage_percentage: float = Field(default=10.0, ge=0, le=50)
    tile_width_ft: Optional[float] = Field(default=None, gt=0)
    tile_height_ft: Optional[float] = Field(default=None, gt=0)
    material_rate: float = Field(..., ge=0)
    labour_rate: float = Field(..., ge=0)
    labour_method: str = Field(default="area")  # area | quantity
    unit: str = Field(default="sq.ft")


class EstimateResponse(BaseModel):
    id: int
    project_id: int
    design_version: int
    material_quantity: float
    wastage_quantity: float
    material_cost: float
    labour_cost: float
    category_total: float
    grand_total: float
    calculation_details: dict[str, Any]
    created_at: datetime

    model_config = {"from_attributes": True}
