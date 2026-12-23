
"""Encounter model for healthcare interactions."""

from datetime import datetime

from sqlalchemy import (
    DateTime,
    ForeignKey,
    Index,
    String,
    func,
    Text
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.database.base import Base


class Encounter(Base):
    """Represents a patient healthcare encounter."""

    __tablename__ = "encounters"
    __table_args__ = (
        Index("ix_encounters_patient_id", "patient_id"),
        Index("ix_encounters_status", "status"),
        {"schema": "clinical"},
    )

    id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True,
    )

    fhir_resource_id: Mapped[str] = mapped_column(
        String(128),
        nullable=False,
        unique=True,
    )
    source_bundle_id: Mapped[str | None] = mapped_column(
        String(128),
        nullable=True,
        index=True,
    )

    source_full_url: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )
    patient_id: Mapped[int] = mapped_column(
        ForeignKey("clinical.patients.id", ondelete="RESTRICT"),
        nullable=False,
    )

    status: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
    )

    encounter_class: Mapped[str | None] = mapped_column(
        String(64),
        nullable=True,
    )

    start_time: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    end_time: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    patient: Mapped["Patient"] = relationship(
        "Patient",
        back_populates="encounters",
    )
    observations: Mapped[list["Observation"]] = relationship(
        "Observation",
        back_populates="encounter",
    )
    conditions: Mapped[list["Condition"]] = relationship(
        "Condition",
        back_populates="encounter",
    )