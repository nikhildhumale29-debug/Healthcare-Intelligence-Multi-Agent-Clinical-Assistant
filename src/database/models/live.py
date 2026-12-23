"""Simulated readings received from Kafka, kept apart from Synthea records."""

from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, Index, String
from sqlalchemy.orm import Mapped, mapped_column

from src.database.base import Base


class LiveReading(Base):
    __tablename__ = "live_readings"
    __table_args__ = (
        Index("ix_live_readings_patient_time", "patient_id", "recorded_at"),
        {"schema": "clinical"},
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    event_id: Mapped[str] = mapped_column(String(36), nullable=False, unique=True)
    patient_id: Mapped[int] = mapped_column(
        ForeignKey("clinical.patients.id", ondelete="CASCADE"), nullable=False
    )
    metric: Mapped[str] = mapped_column(String(32), nullable=False)
    value: Mapped[float] = mapped_column(Float, nullable=False)
    unit: Mapped[str] = mapped_column(String(16), nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
