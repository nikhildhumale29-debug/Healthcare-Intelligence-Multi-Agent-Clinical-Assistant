"""Admin choices: sender address, emergency access and doctor accounts."""

import secrets
from datetime import datetime, timezone

from fastapi import APIRouter, BackgroundTasks, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select

from src.api.admin import Admin, Db, _save
from src.database.models import AppSetting, Appointment, User
from src.security import audit, breakglass, mail_settings, reset, sessions
from src.security.passwords import hash_password

router = APIRouter(prefix="/admin", tags=["admin"])


class SenderIn(BaseModel):
    sender: str = Field(min_length=3, max_length=254)


class EmergencyIn(BaseModel):
    key: str = Field(min_length=1, max_length=200)
    reason: str = Field(min_length=10, max_length=200)


EMAIL = r"^\s*[^@\s]+@[^@\s]+\.[^@\s]+\s*$"


class DoctorIn(BaseModel):
    email: str = Field(max_length=254, pattern=EMAIL)
    full_name: str = Field(min_length=2, max_length=120)


class EmailIn(BaseModel):
    email: str = Field(max_length=254, pattern=EMAIL)


def _free_email(db: Db, value: str, own_id: int = 0) -> str:
    email = value.strip().lower()
    taken = db.scalar(
        select(User.id).where(User.email == email, User.id != own_id)
    )
    if taken:
        raise HTTPException(status_code=409, detail="Email is already used")
    return email


def _invite(tasks: BackgroundTasks, doctor: User) -> None:
    token = reset.create_token(doctor.id, reset.INVITE_SECONDS)
    tasks.add_task(reset.send_invite_email, doctor.email, token)


@router.post("/professionals", status_code=201)
def add_doctor(
    body: DoctorIn, tasks: BackgroundTasks, user: Admin, db: Db
) -> dict[str, int]:
    doctor = User(
        email=_free_email(db, body.email),
        full_name=body.full_name.strip(),
        role="professional",
        # Nobody knows this password; the doctor sets one from the email.
        password_hash=hash_password(secrets.token_urlsafe(32)),
    )
    db.add(doctor)
    db.commit()
    audit.record("professional_added", allowed=True, user_id=user.id)
    _invite(tasks, doctor)
    return {"id": doctor.id}


@router.put("/professionals/{doctor_id}/email", status_code=204)
def change_doctor_email(
    doctor_id: int,
    body: EmailIn,
    tasks: BackgroundTasks,
    user: Admin,
    db: Db,
):
    doctor = db.get(User, doctor_id)
    if doctor is None or doctor.role != "professional":
        raise HTTPException(status_code=404, detail="Professional not found")
    doctor.email = _free_email(db, body.email, doctor.id)
    db.commit()
    sessions.delete_user_sessions(doctor.id)
    audit.record("professional_email_changed", allowed=True, user_id=user.id)
    _invite(tasks, doctor)  # a new link also cancels the earlier one


@router.delete("/professionals/{doctor_id}")
def remove_doctor(
    doctor_id: int, tasks: BackgroundTasks, user: Admin, db: Db
) -> dict[str, int]:
    """Close the account of a doctor who has left. History is kept."""
    doctor = db.get(User, doctor_id, with_for_update=True)
    if doctor is None or doctor.role != "professional":
        raise HTTPException(status_code=404, detail="Professional not found")
    upcoming = list(db.scalars(
        select(Appointment)
        .where(
            Appointment.professional_id == doctor.id,
            Appointment.status != "cancelled",
            Appointment.start_time >= datetime.now(timezone.utc),
        )
        .with_for_update()
    ))
    doctor.active = False
    doctor.available = False
    # Cancel their future bookings, and log and email each one.
    for item in upcoming:
        item.status = "cancelled"
        _save(db, tasks, item, item.start_time, user)
    db.commit()
    sessions.delete_user_sessions(doctor.id)
    reset.revoke_token(doctor.id)
    audit.record("professional_removed", allowed=True, user_id=user.id)
    return {"cancelled": len(upcoming)}


@router.post("/professionals/{doctor_id}/restore", status_code=204)
def restore_doctor(
    doctor_id: int, tasks: BackgroundTasks, user: Admin, db: Db
):
    """Undo a removal. The doctor must set a new password."""
    doctor = db.get(User, doctor_id)
    if doctor is None or doctor.role != "professional" or doctor.active:
        raise HTTPException(status_code=404, detail="Removed doctor not found")
    doctor.active = True
    doctor.available = True
    doctor.password_hash = hash_password(secrets.token_urlsafe(32))
    db.commit()
    audit.record("professional_restored", allowed=True, user_id=user.id)
    _invite(tasks, doctor)


@router.get("/sender")
def read_sender(user: Admin, db: Db) -> dict:
    choices = mail_settings.choices(db)
    row = db.get(AppSetting, mail_settings.KEY)
    return {"selected": row.value if row else choices[0], "choices": choices}


@router.put("/sender", status_code=204)
def choose_sender(body: SenderIn, user: Admin, db: Db):
    if body.sender not in mail_settings.choices(db):
        raise HTTPException(status_code=422, detail="Choose a listed address")
    db.merge(AppSetting(key=mail_settings.KEY, value=body.sender))
    audit.record("sender_changed", allowed=True, user_id=user.id)
    db.commit()


@router.get("/emergency")
def emergency_status(user: Admin) -> dict[str, int]:
    return {"seconds_left": breakglass.seconds_left(user.id)}


@router.post("/emergency")
def start_emergency(body: EmergencyIn, user: Admin) -> dict[str, int]:
    if not breakglass.attempt_allowed(user.id):
        raise HTTPException(status_code=429, detail="Too many attempts. Try later.")
    ok = breakglass.start(user.id, body.key)
    audit.record(
        f"break_glass_start: {body.reason}", allowed=ok, user_id=user.id
    )
    if not ok:
        raise HTTPException(status_code=403, detail="Emergency key not accepted")
    return {"seconds_left": breakglass.SECONDS}


@router.delete("/emergency", status_code=204)
def stop_emergency(user: Admin):
    breakglass.stop(user.id)
    audit.record("break_glass_stop", allowed=True, user_id=user.id)
