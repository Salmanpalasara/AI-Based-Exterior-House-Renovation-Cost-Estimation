from datetime import datetime, timezone

from sqlalchemy import Boolean, Column, DateTime, Float, Integer, JSON, String, Text
from sqlalchemy.orm import relationship

from app.database import Base


def _utcnow():
    return datetime.now(timezone.utc)


class Material(Base):
    __tablename__ = "materials"

    id = Column(Integer, primary_key=True, index=True)
    material_name = Column(String(150), nullable=False, unique=True, index=True)
    category = Column(String(80), nullable=False, index=True)
    description = Column(Text, nullable=True)
    unit = Column(String(40), nullable=False)
    coverage = Column(Float, nullable=False, default=1.0)
    default_coats = Column(Integer, nullable=False, default=1)
    tile_width_ft = Column(Float, nullable=True)
    tile_height_ft = Column(Float, nullable=True)
    material_rate = Column(Float, nullable=False)
    labour_rate = Column(Float, nullable=False)
    labour_method = Column(String(30), nullable=False, default="area")  # 'area' or 'quantity'
    wastage_percentage = Column(Float, nullable=False, default=10.0)
    color_hex = Column(String(20), nullable=True)
    texture_path = Column(String(500), nullable=True)
    applicable_regions = Column(JSON, nullable=True)
    is_sample_rate = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)
    updated_at = Column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False
    )

    assignments = relationship("MaterialAssignment", back_populates="material")

    @property
    def appearance_mode(self) -> str:
        return "image" if (not self.color_hex and self.texture_path) else "color"
