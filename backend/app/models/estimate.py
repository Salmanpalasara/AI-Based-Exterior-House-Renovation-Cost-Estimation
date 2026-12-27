from datetime import datetime, timezone

from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import relationship

from app.database import Base


def _utcnow():
    return datetime.now(timezone.utc)


class Estimate(Base):
    __tablename__ = "estimates"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(
        Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    design_version = Column(Integer, nullable=False, default=1, index=True)
    material_quantity = Column(Float, nullable=False, default=0.0)
    wastage_quantity = Column(Float, nullable=False, default=0.0)
    material_cost = Column(Float, nullable=False, default=0.0)
    labour_cost = Column(Float, nullable=False, default=0.0)
    category_total = Column(Float, nullable=False, default=0.0)
    grand_total = Column(Float, nullable=False, default=0.0)
    calculation_details = Column(JSON, nullable=False)
    created_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)

    project = relationship("Project", back_populates="estimates")


class RedesignVersion(Base):
    __tablename__ = "redesign_versions"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(
        Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    design_version = Column(Integer, nullable=False, default=1, index=True)
    design_name = Column(String(120), nullable=True)
    method = Column(String(50), nullable=False, default="mask_overlay")
    image_path = Column(String(500), nullable=False)
    prompt_used = Column(Text, nullable=True)
    is_visual_approximation = Column(Boolean, nullable=False, default=True)
    status = Column(String(40), nullable=False, default="completed")
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)

    project = relationship("Project", back_populates="redesigns")
