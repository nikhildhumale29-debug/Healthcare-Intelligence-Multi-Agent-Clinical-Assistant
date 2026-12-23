
"""Condition model for clinical diagnoses and health problems."""

from datetime import datetime

from sqlalchemy import (
    DateTime,
    ForeignKey,
    Index,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.database.base import Base


class Condition(Base):
    """Represents a patient's clinical condition or diagnosis."""

    __tablename__ = "conditions"

    __table_args__ = (
        Index("ix_conditions_patient_id", "patient_id"),
        Index("ix_conditions_encounter_id", "encounter_id"),
        Index("ix_conditions_code", "code"),
        Index("ix_conditions_clinical_status", "clinical_status"),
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

    encounter_id: Mapped[int | None] = mapped_column(
        ForeignKey("clinical.encounters.id", ondelete="RESTRICT"),
        nullable=True,
    )

    code: Mapped[str] = mapped_column(
        String(128),
        nullable=False,
    )

    display_name: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )

    clinical_status: Mapped[str | None] = mapped_column(
        String(64),
        nullable=True,
    )

    verification_status: Mapped[str | None] = mapped_column(
        String(64),
        nullable=True,
    )

    severity: Mapped[str | None] = mapped_column(
        String(64),
        nullable=True,
    )

    category: Mapped[str | None] = mapped_column(
        String(128),
        nullable=True,
    )

    body_site: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )

    note: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    onset_time: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    recorded_date: Mapped[datetime | None] = mapped_column(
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
        back_populates="conditions",
    )

    encounter: Mapped["Encounter | None"] = relationship(
        "Encounter",
        back_populates="conditions",
    )
    codings: Mapped[list["ConditionCoding"]] = relationship(
        "ConditionCoding",
        back_populates="condition",
        cascade="all, delete-orphan",
    )