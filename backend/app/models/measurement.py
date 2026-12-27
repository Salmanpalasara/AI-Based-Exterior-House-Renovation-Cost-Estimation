from datetime import datetime, timezone

from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from app.database import Base


def _utcnow():
    return datetime.now(timezone.utc)


class Measurement(Base):
    __tablename__ = "measurements"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(
        Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    region_id = Column(
        Integer,
        ForeignKey("regions.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )
    width = Column(Float, nullable=True)
    height = Column(Float, nullable=True)
    depth = Column(Float, nullable=True)
    area = Column(Float, nullable=True)
    length = Column(Float, nullable=True)
    subtracted_opening_area = Column(Float, nullable=False, default=0.0)
    net_area = Column(Float, nullable=True)
    exposed_sides = Column(Integer, nullable=True, default=3)
    unit = Column(String(30), nullable=False, default="sq.ft")
    measurement_method = Column(String(60), nullable=False, default="assumption")
    reference_dimension = Column(String(200), nullable=True)
    confidence_label = Column(
        String(80), nullable=False, default="Assumption-based estimate"
    )
    confirmation_status = Column(Boolean, nullable=False, default=False)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)
    updated_at = Column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False
    )

    project = relationship("Project", back_populates="measurements")
    region = relationship("Region", back_populates="measurements")
