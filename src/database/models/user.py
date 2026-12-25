"""Application user accounts."""

from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    String,
    Text,
    func,
    true,
)
from sqlalchemy.orm import Mapped, mapped_column

from src.database.base import Base

ROLES = ("patient", "professional", "admin", "pathology")


class User(Base):
    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint(
            "role IN ('patient','professional','admin','pathology')", name="role"
        ),
        CheckConstraint(
            "role <> 'patient' OR patient_id IS NOT NULL", name="patient_link"
        ),
        {"schema": "clinical"},
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    email: Mapped[str] = mapped_column(String(254), nullable=False, unique=True)
    password_hash: Mapped[str] = mapped_column(Text, nullable=False)
    role: Mapped[str] = mapped_column(String(32), nullable=False)
    patient_id: Mapped[int | None] = mapped_column(
        ForeignKey("clinical.patients.id", ondelete="RESTRICT"), nullable=True
    )
    active: Mapped[bool] = mapped_column(nullable=False, default=True)
    full_name: Mapped[str | None] = mapped_column(String(120))
    # Whether a professional can take new appointments.
    available: Mapped[bool] = mapped_column(nullable=False, server_default=true())
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
