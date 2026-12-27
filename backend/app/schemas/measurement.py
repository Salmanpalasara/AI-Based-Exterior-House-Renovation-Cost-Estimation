from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class ReferenceScaleInput(BaseModel):
    reference_label: str = Field(default="Entrance door width", max_length=120)
    actual_value_ft: float = Field(..., gt=0)
    pixel_length: float = Field(..., gt=0)
    orientation: str = Field(default="horizontal")  # horizontal | vertical
    is_assumption: bool = False
    notes: Optional[str] = None


class MeasurementItemInput(BaseModel):
    region_id: int
    width: Optional[float] = Field(default=None, ge=0)
    height: Optional[float] = Field(default=None, ge=0)
    depth: Optional[float] = Field(default=None, ge=0)
    area: Optional[float] = Field(default=None, ge=0)
    length: Optional[float] = Field(default=None, ge=0)
    subtracted_opening_area: Optional[float] = Field(default=None, ge=0)
    exposed_sides: Optional[int] = Field(default=3, ge=1, le=4)
    unit: str = Field(default="sq.ft", max_length=30)
    measurement_method: str = Field(default="user_measured")
    reference_dimension: Optional[str] = Field(default=None, max_length=200)
    confidence_label: Optional[str] = Field(default=None, max_length=80)
    confirmation_status: bool = True
    notes: Optional[str] = None


class MeasurementBatchInput(BaseModel):
    auto_estimate_from_reference: bool = False
    auto_subtract_openings: bool = True
    reference_scale: Optional[ReferenceScaleInput] = None
    measurements: list[MeasurementItemInput] = Field(default_factory=list)


class MeasurementResponse(BaseModel):
    id: int
    project_id: int
    region_id: int
    region_label: Optional[str] = None
    region_type: Optional[str] = None
    width: Optional[float] = None
    height: Optional[float] = None
    depth: Optional[float] = None
    area: Optional[float] = None
    length: Optional[float] = None
    subtracted_opening_area: float = 0.0
    net_area: Optional[float] = None
    exposed_sides: Optional[int] = 3
    unit: str
    measurement_method: str
    reference_dimension: Optional[str] = None
    confidence_label: str
    confirmation_status: bool
    notes: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
