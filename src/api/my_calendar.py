"""A doctor's own appointments and working hours (read only)."""

from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, HTTPException
from sqlalchemy import select

from src.api.admin import Db
from src.database.models import Appointment, Consent, DoctorShift, Patient
from src.healthcare.shifts import today
from src.security import audit
from src.security.access import CurrentUser

router = APIRouter(prefix="/my", tags=["my calendar"])


@router.get("/calendar")
def my_calendar(user: CurrentUser, db: Db) -> dict:
    allowed = user.role == "professional"
    audit.record("my_calendar", allowed=allowed, user_id=user.id)
    if not allowed:
        raise HTTPException(status_code=403, detail="Not allowed")

    since = datetime.now(timezone.utc) - timedelta(days=90)
    # The user id comes from the session, so no one else's can be asked for.
    rows = db.execute(
        select(Appointment, Patient.display_name, Consent.sharing_allowed)
        .join(Patient, Patient.id == Appointment.patient_id)
        .outerjoin(Consent, Consent.patient_id == Appointment.patient_id)
        .where(
            Appointment.professional_id == user.id,
            Appointment.start_time >= since,
        )
        .order_by(Appointment.start_time)
        .limit(500)
    ).all()
    shifts = db.scalars(
        select(DoctorShift)
        .where(DoctorShift.professional_id == user.id, DoctorShift.day >= today())
        .order_by(DoctorShift.day)
    )
    return {
        "appointments": [
            {
                "id": item.id,
                "patient_id": item.patient_id,
                "patient_name": name or f"Patient {item.patient_id}",
                "start_time": item.start_time,
                "status": item.status,
                "record_shared": sharing is not False,
            }
            for item, name, sharing in rows
        ],
        "hours": [
            {
                "day": s.day,
                "start": s.start_time.strftime("%H:%M"),
                "end": s.end_time.strftime("%H:%M"),
            }
            for s in shifts
        ],
    }
