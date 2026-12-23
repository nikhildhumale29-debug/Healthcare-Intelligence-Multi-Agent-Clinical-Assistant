"""The hours a doctor works on one day (local time)."""

from datetime import date, time

from sqlalchemy import CheckConstraint, Date, ForeignKey, Time
from sqlalchemy.orm import Mapped, mapped_column

from src.database.base import Base


class DoctorShift(Base):
    __tablename__ = "doctor_shifts"
    __table_args__ = (
        CheckConstraint("end_time > start_time", name="hours"),
        {"schema": "clinical"},
    )

    professional_id: Mapped[int] = mapped_column(
        ForeignKey("clinical.users.id", ondelete="CASCADE"), primary_key=True
    )
    day: Mapped[date] = mapped_column(Date, primary_key=True)
    start_time: Mapped[time] = mapped_column(Time, nullable=False)
    end_time: Mapped[time] = mapped_column(Time, nullable=False)
