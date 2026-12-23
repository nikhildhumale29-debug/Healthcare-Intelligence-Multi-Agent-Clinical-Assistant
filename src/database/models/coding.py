
"""Structured FHIR Coding models for clinical resources."""

from sqlalchemy import (
    Boolean,
    ForeignKey,
    Index,
    Integer,
    String,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.database.base import Base


class ObservationCoding(Base):
    """Coding attached to a FHIR Observation CodeableConcept."""

    __tablename__ = "observation_codings"

    __table_args__ = (
        Index("ix_observation_codings_system_code", "system", "code"),
        {"schema": "clinical"},
    )

    id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True,
    )

    observation_id: Mapped[int] = mapped_column(
        ForeignKey("clinical.observations.id", ondelete="CASCADE"),
        nullable=False,
    )

    system: Mapped[str | None] = mapped_column(
        String(512),
        nullable=True,
    )

    code: Mapped[str] = mapped_column(
        String(128),
        nullable=False,
    )

    display: Mapped[str | None] = mapped_column(
        String(512),
        nullable=True,
    )

    version: Mapped[str | None] = mapped_column(
        String(128),
        nullable=True,
    )

    user_selected: Mapped[bool | None] = mapped_column(
        Boolean,
        nullable=True,
    )

    sequence: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )

    observation: Mapped["Observation"] = relationship(
        "Observation",
        back_populates="codings",
    )


class ConditionCoding(Base):
    """Coding attached to a FHIR Condition CodeableConcept."""

    __tablename__ = "condition_codings"

    __table_args__ = (
        Index("ix_condition_codings_system_code", "system", "code"),
        {"schema": "clinical"},
    )

    id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True,
    )

    condition_id: Mapped[int] = mapped_column(
        ForeignKey("clinical.conditions.id", ondelete="CASCADE"),
        nullable=False,
    )

    system: Mapped[str | None] = mapped_column(
        String(512),
        nullable=True,
    )

    code: Mapped[str] = mapped_column(
        String(128),
        nullable=False,
    )

    display: Mapped[str | None] = mapped_column(
        String(512),
        nullable=True,
    )

    version: Mapped[str | None] = mapped_column(
        String(128),
        nullable=True,
    )

    user_selected: Mapped[bool | None] = mapped_column(
        Boolean,
        nullable=True,
    )

    sequence: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )

    condition: Mapped["Condition"] = relationship(
        "Condition",
        back_populates="codings",
    )
