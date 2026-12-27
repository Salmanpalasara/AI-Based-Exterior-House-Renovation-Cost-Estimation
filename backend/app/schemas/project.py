from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, Field, field_validator


class ProjectCreate(BaseModel):
    project_name: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = Field(default=None, max_length=1000)

    @field_validator("project_name")
    @classmethod
    def strip_name(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("Project name cannot be empty.")
        return v


class ProjectUpdate(BaseModel):
    project_name: Optional[str] = Field(default=None, min_length=1, max_length=200)
    description: Optional[str] = Field(default=None, max_length=1000)
    project_status: Optional[str] = Field(default=None, max_length=50)
    active_design_version: Optional[int] = Field(default=None, ge=1)
    reference_scale: Optional[dict[str, Any]] = None

    @field_validator("project_name")
    @classmethod
    def strip_optional_name(cls, v: Optional[str]) -> Optional[str]:
        if v is not None:
            v = v.strip()
            if not v:
                raise ValueError("Project name cannot be empty.")
        return v


class ProjectSummary(BaseModel):
    id: int
    project_name: str
    description: Optional[str] = None
    original_image_path: Optional[str] = None
    redesigned_image_path: Optional[str] = None
    image_width: Optional[int] = None
    image_height: Optional[int] = None
    image_quality: Optional[dict[str, Any]] = None
    reference_scale: Optional[dict[str, Any]] = None
    active_design_version: int = 1
    project_status: str
    region_count: int = 0
    latest_grand_total: Optional[float] = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ImageValidationResponse(BaseModel):
    valid: bool
    format: Optional[str] = None
    width: Optional[int] = None
    height: Optional[int] = None
    file_size_bytes: Optional[int] = None
    file_size_mb: Optional[float] = None
    blur_score: Optional[float] = None
    brightness: Optional[float] = None
    contrast: Optional[float] = None
    quality_rating: str = "unknown"
    warnings: list[str] = Field(default_factory=list)
    recommendations: list[str] = Field(default_factory=list)
    errors: list[str] = Field(default_factory=list)
