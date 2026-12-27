from datetime import datetime, timezone

from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, JSON, String
from sqlalchemy.orm import relationship

from app.database import Base


def _utcnow():
    return datetime.now(timezone.utc)


class Region(Base):
    __tablename__ = "regions"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(
        Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    label = Column(String(120), nullable=False)
    region_type = Column(String(60), nullable=False, index=True)
    polygon_coordinates = Column(JSON, nullable=False)
    mask_path = Column(String(500), nullable=True)
    width = Column(Float, nullable=True)
    height = Column(Float, nullable=True)
    depth = Column(Float, nullable=True)
    area = Column(Float, nullable=True)
    length = Column(Float, nullable=True)
    unit = Column(String(30), nullable=False, default="sq.ft")
    measurement_method = Column(String(60), nullable=True)
    exposed_sides = Column(Integer, nullable=True, default=3)
    confirmation_status = Column(Boolean, nullable=False, default=False)
    source_type = Column(String(40), nullable=False, default="manual")
    parent_region_id = Column(Integer, nullable=True)
    created_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)
    updated_at = Column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False
    )

    project = relationship("Project", back_populates="regions")
    assignments = relationship(
        "MaterialAssignment", back_populates="region", cascade="all, delete-orphan"
    )
    measurements = relationship(
        "Measurement", back_populates="region", cascade="all, delete-orphan"
    )
