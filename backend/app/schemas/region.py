from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field, field_validator

VALID_REGION_TYPES = {
    "main_wall",
    "balcony_wall",
    "window",
    "door",
    "pillar",
    "parapet_wall",
    "railing",
    "gate",
    "roof_edge",
    "decorative_panel",
    "other",
}


class RegionBase(BaseModel):
    label: str = Field(..., min_length=1, max_length=120)
    region_type: str = Field(..., min_length=1, max_length=60)
    polygon_coordinates: list[list[float]] = Field(..., min_length=3)
    width: Optional[float] = Field(default=None, ge=0)
    height: Optional[float] = Field(default=None, ge=0)
    depth: Optional[float] = Field(default=None, ge=0)
    area: Optional[float] = Field(default=None, ge=0)
    length: Optional[float] = Field(default=None, ge=0)
    unit: str = Field(default="sq.ft", max_length=30)
    measurement_method: Optional[str] = Field(default=None, max_length=60)
    exposed_sides: Optional[int] = Field(default=3, ge=1, le=4)
    confirmation_status: bool = False
    source_type: str = Field(default="manual", max_length=40)
    parent_region_id: Optional[int] = None

    @field_validator("polygon_coordinates")
    @classmethod
    def validate_polygon(cls, coords: list[list[float]]) -> list[list[float]]:
        if len(coords) < 3:
            raise ValueError("A region polygon must contain at least 3 points.")
        for pt in coords:
            if not isinstance(pt, list) or len(pt) != 2:
                raise ValueError("Each polygon coordinate must be an [x, y] pair.")
            if pt[0] < 0 or pt[1] < 0:
                raise ValueError("Polygon coordinates cannot be negative.")
        return coords

    @field_validator("region_type")
    @classmethod
    def validate_region_type(cls, rt: str) -> str:
        rt_clean = rt.strip().lower().replace(" ", "_")
        if rt_clean not in VALID_REGION_TYPES:
            raise ValueError(
                f"Invalid region_type '{rt}'. Allowed: {', '.join(sorted(VALID_REGION_TYPES))}"
            )
        return rt_clean


class RegionCreate(RegionBase):
    pass


class RegionUpdate(BaseModel):
    label: Optional[str] = Field(default=None, min_length=1, max_length=120)
    region_type: Optional[str] = Field(default=None, min_length=1, max_length=60)
    polygon_coordinates: Optional[list[list[float]]] = None
    width: Optional[float] = Field(default=None, ge=0)
    height: Optional[float] = Field(default=None, ge=0)
    depth: Optional[float] = Field(default=None, ge=0)
    area: Optional[float] = Field(default=None, ge=0)
    length: Optional[float] = Field(default=None, ge=0)
    unit: Optional[str] = Field(default=None, max_length=30)
    measurement_method: Optional[str] = Field(default=None, max_length=60)
    exposed_sides: Optional[int] = Field(default=None, ge=1, le=4)
    confirmation_status: Optional[bool] = None
    source_type: Optional[str] = Field(default=None, max_length=40)
    parent_region_id: Optional[int] = None

    @field_validator("polygon_coordinates")
    @classmethod
    def validate_optional_polygon(
        cls, coords: Optional[list[list[float]]]
    ) -> Optional[list[list[float]]]:
        if coords is not None:
            if len(coords) < 3:
                raise ValueError("A region polygon must contain at least 3 points.")
            for pt in coords:
                if not isinstance(pt, list) or len(pt) != 2:
                    raise ValueError("Each polygon coordinate must be an [x, y] pair.")
                if pt[0] < 0 or pt[1] < 0:
                    raise ValueError("Polygon coordinates cannot be negative.")
        return coords

    @field_validator("region_type")
    @classmethod
    def validate_optional_region_type(cls, rt: Optional[str]) -> Optional[str]:
        if rt is not None:
            rt_clean = rt.strip().lower().replace(" ", "_")
            if rt_clean not in VALID_REGION_TYPES:
                raise ValueError(
                    f"Invalid region_type '{rt}'. Allowed: {', '.join(sorted(VALID_REGION_TYPES))}"
                )
            return rt_clean
        return rt


class RegionResponse(BaseModel):
    id: int
    project_id: int
    label: str
    region_type: str
    polygon_coordinates: list[list[float]]
    mask_path: Optional[str] = None
    width: Optional[float] = None
    height: Optional[float] = None
    depth: Optional[float] = None
    area: Optional[float] = None
    length: Optional[float] = None
    unit: str
    measurement_method: Optional[str] = None
    exposed_sides: Optional[int] = 3
    confirmation_status: bool
    source_type: str
    parent_region_id: Optional[int] = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class AssistSegmentRequest(BaseModel):
    point_x: float = Field(..., ge=0)
    point_y: float = Field(..., ge=0)
    box_padding: int = Field(default=120, ge=20, le=600)
    method: str = Field(default="auto")  # auto | sam | cv_grabcut


class AssistSegmentResponse(BaseModel):
    method_used: str
    is_ai_model: bool
    label_notice: str
    polygon_coordinates: list[list[float]]
    confidence_note: str
