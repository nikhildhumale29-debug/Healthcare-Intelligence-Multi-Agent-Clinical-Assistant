
"""Patient model for the Healthcare Intelligence platform."""

from datetime import date, datetime
from sqlalchemy import Boolean, Date, DateTime, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.database.base import Base


class Patient(Base):
    """Pseudonymous patient record mapped from FHIR R4 Patient resources."""

    __tablename__ = "patients"
    __table_args__ = {"schema": "clinical"}

    id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True,
    )

    fhir_resource_id: Mapped[str] = mapped_column(
        String(128),
        nullable=False,
        unique=True,
        index=True,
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
    identifier: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
        index=True,
    )

    # A made-up name for the demo; not taken from the dataset.
    display_name: Mapped[str | None] = mapped_column(String(120))

    gender: Mapped[str | None] = mapped_column(
        String(32),
        nullable=True,
    )

    birth_date: Mapped[date | None] = mapped_column(
        Date,
        nullable=True,
    )

    phone: Mapped[str | None] = mapped_column(String(32), nullable=True)
    email: Mapped[str | None] = mapped_column(String(254), nullable=True)
    address: Mapped[str | None] = mapped_column(Text, nullable=True)

    active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    encounters: Mapped[list["Encounter"]] = relationship(
        "Encounter",
        back_populates="patient",
    )
    observations: Mapped[list["Observation"]] = relationship(
        "Observation",
        back_populates="patient",
    )
    conditions: Mapped[list["Condition"]] = relationship(
        "Condition",
        back_populates="patient",
    )