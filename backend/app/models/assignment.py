from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, Float, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import relationship

from app.database import Base


def _utcnow():
    return datetime.now(timezone.utc)


class MaterialAssignment(Base):
    __tablename__ = "material_assignments"
    __table_args__ = (
        UniqueConstraint(
            "project_id", "region_id", "design_version", name="uq_project_region_design"
        ),
    )

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(
        Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    region_id = Column(
        Integer, ForeignKey("regions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    material_id = Column(
        Integer, ForeignKey("materials.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    selected_material_rate = Column(Float, nullable=False)
    selected_coverage = Column(Float, nullable=False)
    selected_labour_rate = Column(Float, nullable=False)
    selected_labour_method = Column(String(30), nullable=False, default="area")
    selected_wastage_percentage = Column(Float, nullable=False, default=10.0)
    selected_coats = Column(Integer, nullable=False, default=1)
    selected_tile_width_ft = Column(Float, nullable=True)
    selected_tile_height_ft = Column(Float, nullable=True)
    design_version = Column(Integer, nullable=False, default=1, index=True)
    design_name = Column(String(120), nullable=True, default="Design 1")
    created_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)
    updated_at = Column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False
    )

    project = relationship("Project", back_populates="assignments")
    region = relationship("Region", back_populates="assignments")
    material = relationship("Material", back_populates="assignments")
