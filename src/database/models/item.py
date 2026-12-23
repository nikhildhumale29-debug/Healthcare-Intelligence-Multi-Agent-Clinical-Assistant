"""Medicines, allergies, procedures and immunizations in one table."""

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, String
from sqlalchemy.orm import Mapped, mapped_column

from src.database.base import Base


class ClinicalItem(Base):
    __tablename__ = "clinical_items"
    __table_args__ = (
        Index("ix_clinical_items_patient_kind", "patient_id", "kind"),
        {"schema": "clinical"},
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    patient_id: Mapped[int] = mapped_column(
        ForeignKey("clinical.patients.id", ondelete="CASCADE"), nullable=False
    )
    kind: Mapped[str] = mapped_column(String(32), nullable=False)
    fhir_resource_id: Mapped[str] = mapped_column(
        String(128), nullable=False, unique=True
    )
    code: Mapped[str | None] = mapped_column(String(128))
    display_name: Mapped[str | None] = mapped_column(String(512))
    status: Mapped[str | None] = mapped_column(String(64))
    event_time: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
