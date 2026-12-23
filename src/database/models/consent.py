"""A patient's choice about sharing their record with professionals."""

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column

from src.database.base import Base


class Consent(Base):
    """No row means sharing is allowed; the patient can switch it off."""

    __tablename__ = "consents"
    __table_args__ = {"schema": "clinical"}

    patient_id: Mapped[int] = mapped_column(
        ForeignKey("clinical.patients.id", ondelete="CASCADE"),
        primary_key=True,
        autoincrement=False,
    )
    sharing_allowed: Mapped[bool] = mapped_column(nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )
