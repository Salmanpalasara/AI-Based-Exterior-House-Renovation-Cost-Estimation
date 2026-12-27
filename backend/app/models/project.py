from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, Integer, JSON, String, Text
from sqlalchemy.orm import relationship

from app.database import Base


def _utcnow():
    return datetime.now(timezone.utc)


class Project(Base):
    __tablename__ = "projects"

    id = Column(Integer, primary_key=True, index=True)
    project_name = Column(String(200), nullable=False, index=True)
    description = Column(Text, nullable=True)
    original_image_path = Column(String(500), nullable=True)
    redesigned_image_path = Column(String(500), nullable=True)
    image_width = Column(Integer, nullable=True)
    image_height = Column(Integer, nullable=True)
    image_quality = Column(JSON, nullable=True)
    reference_scale = Column(JSON, nullable=True)
    active_design_version = Column(Integer, nullable=False, default=1)
    project_status = Column(String(50), nullable=False, default="draft", index=True)
    created_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)
    updated_at = Column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False
    )

    regions = relationship(
        "Region", back_populates="project", cascade="all, delete-orphan"
    )
    assignments = relationship(
        "MaterialAssignment", back_populates="project", cascade="all, delete-orphan"
    )
    measurements = relationship(
        "Measurement", back_populates="project", cascade="all, delete-orphan"
    )
    estimates = relationship(
        "Estimate", back_populates="project", cascade="all, delete-orphan"
    )
    redesigns = relationship(
        "RedesignVersion", back_populates="project", cascade="all, delete-orphan"
    )
