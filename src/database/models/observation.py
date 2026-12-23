
"""Observation model for clinical measurements and findings."""

from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    DateTime,
    ForeignKey,
    Index,
    Numeric,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.database.base import Base


class Observation(Base):
    """Represents a clinical observation from a FHIR R4 resource."""

    __tablename__ = "observations"

    __table_args__ = (
        Index("ix_observations_patient_id", "patient_id"),
        Index("ix_observations_encounter_id", "encounter_id"),
        Index("ix_observations_code", "code"),
        Index("ix_observations_effective_time", "effective_time"),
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

    value_numeric: Mapped[Decimal | None] = mapped_column(
        Numeric(20, 6),
        nullable=True,
    )

    value_text: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    unit: Mapped[str | None] = mapped_column(
        String(64),
        nullable=True,
    )

    status: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
    )

    effective_time: Mapped[datetime | None] = mapped_column(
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
        back_populates="observations",
    )

    encounter: Mapped["Encounter | None"] = relationship(
        "Encounter",
        back_populates="observations",
    )
    codings: Mapped[list["ObservationCoding"]] = relationship(
        "ObservationCoding",
        back_populates="observation",
        cascade="all, delete-orphan",
    )
