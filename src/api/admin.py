"""Admin dashboard: professionals and appointments. No medical records."""

import os
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from typing import Annotated, Literal

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from pydantic import AwareDatetime, BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from src.database.connection import get_db
from src.database.models import Appointment, AppointmentLog, Patient, User
from src.healthcare.shifts import fits_hours
from src.security import audit, reset
from src.security.access import CurrentUser

SLOT = timedelta(minutes=30)


def require_admin(user: CurrentUser) -> User:
    allowed = user.role == "admin"
    audit.record("admin_access", allowed=allowed, user_id=user.id)
    if not allowed:
        raise HTTPException(status_code=403, detail="Not allowed")
    return user


router = APIRouter(prefix="/admin", tags=["admin"])
Admin = Annotated[User, Depends(require_admin)]
Db = Annotated[Session, Depends(get_db)]


class UserUpdate(BaseModel):
    full_name: str | None = Field(default=None, max_length=120)
    available: bool | None = None


class BookIn(BaseModel):
    professional_id: int = Field(gt=0, le=2_147_483_647)
    patient_id: int = Field(gt=0, le=2_147_483_647)
    start_time: AwareDatetime


class ChangeIn(BaseModel):
    action: Literal["reschedule", "cancel"]
    start_time: AwareDatetime | None = None


@router.get("/dashboard")
def dashboard(user: Admin, db: Db) -> dict:
    now = datetime.now(timezone.utc)
    people = list(db.scalars(
        select(User)
        .where(User.role.in_(["professional", "patient"]), User.active.is_(True))
        .order_by(User.id)
    ))
    appointments = list(db.scalars(
        select(Appointment).order_by(Appointment.start_time.desc()).limit(200)
    ))
    log = list(db.scalars(
        select(AppointmentLog).order_by(AppointmentLog.id.desc()).limit(100)
    ))
    upcoming = (Appointment.status != "cancelled", Appointment.start_time >= now)
    per_professional = dict(db.execute(
        select(Appointment.professional_id, func.count())
        .where(*upcoming)
        .group_by(Appointment.professional_id)
    ).all())

    def person(item: User) -> dict:
        return {
            "id": item.id,
            "full_name": item.full_name,
            "email": item.email,
            "patient_id": item.patient_id,
            "available": item.available,
            "upcoming": per_professional.get(item.id, 0),
        }

    professionals = [person(p) for p in people if p.role == "professional"]
    removed = list(db.scalars(
        select(User)
        .where(User.role == "professional", User.active.is_(False))
        .order_by(User.id)
    ))
    return {
        "counts": {
            "professionals": len(professionals),
            "available": sum(p["available"] for p in professionals),
            "upcoming_appointments": sum(per_professional.values()),
            "patients_with_appointments": db.scalar(
                select(func.count(func.distinct(Appointment.patient_id)))
                .where(*upcoming)
            ),
        },
        "professionals": professionals,
        "removed": [person(p) for p in removed],
        # Names for patients with appointments or accounts.
        "patient_names": dict(db.execute(
            select(Patient.id, Patient.display_name).where(Patient.id.in_(
                [a.patient_id for a in appointments]
                + [p.patient_id for p in people if p.patient_id]
            ))
        ).all()),
        "patients": [person(p) for p in people if p.role == "patient"],
        "appointments": [
            {
                "id": a.id,
                "professional_id": a.professional_id,
                "patient_id": a.patient_id,
                "start_time": a.start_time,
                "status": a.status,
            }
            for a in appointments
        ],
        "log": [
            {
                "id": entry.id,
                "appointment_id": entry.appointment_id,
                "action": entry.action,
                "old_time": entry.old_time,
                "new_time": entry.new_time,
                "changed_by": entry.changed_by,
                "changed_at": entry.changed_at,
            }
            for entry in log
        ],
    }


@router.put("/users/{user_id}", status_code=204)
def update_user(user_id: int, body: UserUpdate, user: Admin, db: Db):
    target = db.get(User, user_id)
    if target is None or target.role == "admin":
        raise HTTPException(status_code=404, detail="User not found")
    if body.full_name is not None:
        target.full_name = body.full_name.strip() or None
    if body.available is not None:
        target.available = body.available
    audit.record("user_updated", allowed=True, user_id=user.id)
    db.commit()


def _check_slot(
    db: Session, professional_id: int, start: datetime, skip_id: int = 0
) -> None:
    if start <= datetime.now(timezone.utc):
        raise HTTPException(status_code=422, detail="Time must be in the future")
    # Lock the professional so two bookings cannot take the same slot.
    professional = db.scalar(
        select(User).where(User.id == professional_id).with_for_update()
    )
    if professional is None or professional.role != "professional":
        raise HTTPException(status_code=404, detail="Professional not found")
    if not professional.active or not professional.available:
        raise HTTPException(status_code=409, detail="Professional is not available")
    if not fits_hours(db, professional_id, start, SLOT):
        raise HTTPException(
            status_code=409, detail="Outside the doctor's working hours"
        )
    clash = db.scalar(select(Appointment.id).where(
        Appointment.professional_id == professional_id,
        Appointment.id != skip_id,
        Appointment.status != "cancelled",
        Appointment.start_time > start - SLOT,
        Appointment.start_time < start + SLOT,
    ).limit(1))
    if clash:
        raise HTTPException(status_code=409, detail="That time is already booked")


def _save(
    db: Session,
    tasks: BackgroundTasks,
    item: Appointment,
    old_time: datetime | None,
    admin: User,
) -> None:
    db.add(AppointmentLog(
        appointment_id=item.id,
        action=item.status,
        old_time=old_time,
        new_time=item.start_time,
        changed_by=admin.id,
    ))
    emails = list(db.scalars(select(User.email).where(
        (User.id == item.professional_id)
        | ((User.role == "patient") & (User.patient_id == item.patient_id)),
        User.active.is_(True),
    )))
    audit.record(
        "appointment_" + item.status,
        allowed=True,
        user_id=admin.id,
        patient_id=item.patient_id,
    )
    db.commit()

    when = item.start_time.astimezone(timezone.utc)
    for email in emails:
        message = EmailMessage()
        message["Subject"] = f"Appointment {item.status}"
        message["From"] = os.getenv("SMTP_FROM", "no-reply@healthcare.local")
        message["To"] = email
        message.set_content(
            f"Appointment {item.id} on {when:%d %B %Y at %H:%M} UTC "
            f"is {item.status}."
        )
        tasks.add_task(reset.deliver, message)


@router.post("/appointments", status_code=201)
def book(body: BookIn, tasks: BackgroundTasks, user: Admin, db: Db) -> dict:
    if db.get(Patient, body.patient_id) is None:
        raise HTTPException(status_code=404, detail="Patient not found")
    _check_slot(db, body.professional_id, body.start_time)
    item = Appointment(**body.model_dump(), status="scheduled")
    db.add(item)
    db.flush()
    _save(db, tasks, item, None, user)
    return {"id": item.id}


@router.patch("/appointments/{appointment_id}", status_code=204)
def change(
    appointment_id: int,
    body: ChangeIn,
    tasks: BackgroundTasks,
    user: Admin,
    db: Db,
):
    item = db.get(Appointment, appointment_id, with_for_update=True)
    if item is None:
        raise HTTPException(status_code=404, detail="Appointment not found")
    if item.status == "cancelled":
        raise HTTPException(status_code=409, detail="Appointment is cancelled")
    old_time = item.start_time
    if body.action == "cancel":
        item.status = "cancelled"
    else:
        if body.start_time is None:
            raise HTTPException(status_code=422, detail="Choose a new time")
        _check_slot(db, item.professional_id, body.start_time, skip_id=item.id)
        item.start_time = body.start_time
        item.status = "rescheduled"
    _save(db, tasks, item, old_time, user)
