"""Admin: add a new patient with contact details and an optional login."""

import re
import secrets
from datetime import date
from typing import Literal
from uuid import uuid4

from fastapi import APIRouter, BackgroundTasks, HTTPException
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import select

from src.api.admin import Admin, Db
from src.api.admin_tools import EMAIL, _free_email, _invite
from src.database.models import Patient, User
from src.security import audit
from src.security.passwords import hash_password

router = APIRouter(prefix="/admin", tags=["admin"])

PHONE = r"^\+?[0-9][0-9 ()\-]{6,30}$"


class PatientIn(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    gender: Literal["female", "male", "other", "unknown"] | None = None
    birth_date: date | None = None
    phone: str | None = Field(default=None, max_length=32, pattern=PHONE)
    email: str | None = Field(default=None, max_length=254, pattern=EMAIL)
    address: str | None = Field(default=None, max_length=500)
    # When true, a patient login is created and a set-password link is emailed.
    create_login: bool = False

    @field_validator("phone", "email", "address", mode="before")
    @classmethod
    def blank_to_none(cls, value):
        if isinstance(value, str) and not value.strip():
            return None
        return value


@router.get("/patients")
def list_patients(user: Admin, db: Db) -> list[dict]:
    """Patient contact details only. No medical records."""
    audit.record("admin_patient_list", allowed=True, user_id=user.id)
    patients = db.scalars(select(Patient).order_by(Patient.id.desc()).limit(5000)).all()
    with_login = set(db.scalars(
        select(User.patient_id).where(User.role == "patient", User.patient_id.is_not(None))
    ))
    return [
        {
            "id": p.id,
            "display_name": p.display_name,
            "gender": p.gender,
            "birth_date": p.birth_date.isoformat() if p.birth_date else None,
            "phone": p.phone,
            "email": p.email,
            "address": p.address,
            "has_login": p.id in with_login,
        }
        for p in patients
    ]


class PhoneIn(BaseModel):
    # null or blank removes the number.
    phone: str | None = Field(default=None, max_length=32)


@router.put("/patients/{patient_id}/phone", status_code=204)
def set_phone(patient_id: int, body: PhoneIn, user: Admin, db: Db):
    patient = db.get(Patient, patient_id)
    if patient is None:
        raise HTTPException(status_code=404, detail="Patient not found")
    number = re.sub(r"[ ()\-]", "", body.phone or "")
    if number and not re.fullmatch(r"\+[1-9]\d{7,14}", number):
        raise HTTPException(
            status_code=422, detail="Use a country code, like +919876543210"
        )
    patient.phone = number or None
    db.commit()
    # The number itself is kept out of the audit log.
    audit.record(
        "patient_phone_changed" if number else "patient_phone_removed",
        allowed=True,
        user_id=user.id,
        patient_id=patient_id,
    )


@router.post("/patients", status_code=201)
def add_patient(
    body: PatientIn, tasks: BackgroundTasks, user: Admin, db: Db
) -> dict:
    if body.birth_date and body.birth_date > date.today():
        raise HTTPException(status_code=422, detail="Birth date cannot be in the future")
    if body.create_login and not body.email:
        raise HTTPException(status_code=422, detail="An email is needed to create a login")

    email = body.email.strip().lower() if body.email else None
    if body.create_login:
        email = _free_email(db, body.email)  # 409 if already used

    patient = Patient(
        # Not from the FHIR dataset: a unique id for patients added here.
        fhir_resource_id=f"manual-{uuid4().hex}",
        display_name=body.full_name.strip(),
        gender=body.gender,
        birth_date=body.birth_date,
        phone=body.phone.strip() if body.phone else None,
        email=email,
        address=body.address.strip() if body.address else None,
    )
    db.add(patient)
    db.flush()

    account = None
    if body.create_login:
        account = User(
            email=email,
            full_name=patient.display_name,
            role="patient",
            patient_id=patient.id,
            # Nobody knows this password; the patient sets one from the email.
            password_hash=hash_password(secrets.token_urlsafe(32)),
        )
        db.add(account)
        db.flush()

    db.commit()
    audit.record("patient_added", allowed=True, user_id=user.id, patient_id=patient.id)
    if account is not None:
        _invite(tasks, account)
    return {"id": patient.id, "login_created": account is not None}
