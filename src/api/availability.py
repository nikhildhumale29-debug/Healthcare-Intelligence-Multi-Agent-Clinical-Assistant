"""Admin view and editing of doctor working hours."""

from datetime import date, time, timedelta

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select

from src.api.admin import Admin, Db
from src.database.models import DoctorShift, User
from src.healthcare.shifts import today
from src.security import audit

router = APIRouter(prefix="/admin/availability", tags=["admin"])

DAYS_SHOWN = 11  # today and the next 10 days


class HoursIn(BaseModel):
    professional_id: int = Field(gt=0, le=2_147_483_647)
    first_day: date
    days: int = Field(ge=1, le=DAYS_SHOWN)
    start_time: time
    end_time: time


@router.get("")
def read_availability(user: Admin, db: Db) -> dict:
    first = today()
    wanted = [first + timedelta(days=n) for n in range(DAYS_SHOWN)]
    # Doctors switched to "Not available" are left out.
    rows = db.execute(
        select(DoctorShift, User)
        .join(User, User.id == DoctorShift.professional_id)
        .where(
            DoctorShift.day.in_(wanted),
            User.role == "professional",
            User.active.is_(True),
            User.available.is_(True),
        )
        .order_by(DoctorShift.day, DoctorShift.start_time, User.id)
    ).all()

    by_day: dict[date, list[dict]] = {day: [] for day in wanted}
    for shift, doctor in rows:
        by_day[shift.day].append({
            "id": doctor.id,
            "name": doctor.full_name or doctor.email,
            "start": shift.start_time.strftime("%H:%M"),
            "end": shift.end_time.strftime("%H:%M"),
        })
    return {
        "today": first,
        "available_today": len(by_day[first]),
        "days": [{"date": day, "doctors": by_day[day]} for day in wanted],
    }


@router.put("", status_code=204)
def set_hours(body: HoursIn, user: Admin, db: Db):
    doctor = db.get(User, body.professional_id)
    if doctor is None or doctor.role != "professional":
        raise HTTPException(status_code=404, detail="Professional not found")
    if body.end_time <= body.start_time:
        raise HTTPException(status_code=422, detail="End must be after start")
    last = body.first_day + timedelta(days=body.days - 1)
    if body.first_day < today() or last > today() + timedelta(days=60):
        raise HTTPException(
            status_code=422, detail="Choose dates from today to 60 days ahead"
        )

    for number in range(body.days):
        db.merge(DoctorShift(
            professional_id=doctor.id,
            day=body.first_day + timedelta(days=number),
            start_time=body.start_time,
            end_time=body.end_time,
        ))
    audit.record("doctor_hours_set", allowed=True, user_id=user.id)
    db.commit()


@router.delete("/{professional_id}/{day}", status_code=204)
def remove_hours(professional_id: int, day: date, user: Admin, db: Db):
    shift = db.get(DoctorShift, (professional_id, day))
    if shift is None:
        raise HTTPException(status_code=404, detail="No hours on that day")
    db.delete(shift)
    audit.record("doctor_hours_removed", allowed=True, user_id=user.id)
    db.commit()
