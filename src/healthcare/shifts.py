"""Doctor working hours. Dates and times are in the clinic's time zone."""

import os
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.database.models import DoctorShift


def clinic_zone() -> ZoneInfo:
    return ZoneInfo(os.getenv("APP_TIMEZONE", "Asia/Kolkata"))


def today() -> date:
    return datetime.now(clinic_zone()).date()


def fits_hours(
    db: Session, professional_id: int, start: datetime, length: timedelta
) -> bool:
    """False if the doctor has a schedule and this time is outside it.

    A doctor with no upcoming hours entered has no schedule to check.
    """
    has_schedule = db.scalar(
        select(DoctorShift.day)
        .where(
            DoctorShift.professional_id == professional_id,
            DoctorShift.day >= today(),
        )
        .limit(1)
    )
    if has_schedule is None:
        return True

    local = start.astimezone(clinic_zone())
    end = local + length
    shift = db.get(DoctorShift, (professional_id, local.date()))
    return (
        shift is not None
        and end.date() == local.date()
        and shift.start_time <= local.time()
        and end.time() <= shift.end_time
    )
