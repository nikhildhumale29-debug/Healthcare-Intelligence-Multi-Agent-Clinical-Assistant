"""Text a patient about an appointment. Doctors and admins only."""

from datetime import datetime, timezone
import re
from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import AwareDatetime, BaseModel

from src.api.admin import Db
from src.database.models import Patient
from src.healthcare.shifts import clinic_zone
from src.security import audit, sessions, sms
from src.security.access import CurrentUser, require_patient_access

router = APIRouter(prefix="/patients", tags=["appointments"])


class SmsIn(BaseModel):
    appointment_time: AwareDatetime
    status: Literal["scheduled", "rescheduled", "cancelled"]


@router.post("/{patient_id}/appointment-sms")
def send(patient_id: int, body: SmsIn, user: CurrentUser, db: Db) -> dict[str, str]:
    if user.role not in ("professional", "admin"):
        raise HTTPException(status_code=403, detail="Not allowed")
    # A doctor needs the patient's consent; an admin only handles bookings.
    if user.role == "professional":
        require_patient_access(patient_id, user, db)
    if body.appointment_time <= datetime.now(timezone.utc):
        raise HTTPException(status_code=422, detail="Time must be in the future")

    # The number always comes from the database, never from the request.
    patient = db.get(Patient, patient_id)
    if patient is None or not patient.phone:
        raise HTTPException(status_code=404, detail="Patient has no mobile number")
    number = re.sub(r"[ ()\-]", "", patient.phone)
    if not re.fullmatch(r"\+[1-9]\d{7,14}", number):
        raise HTTPException(
            status_code=422, detail="Mobile number needs a country code, like +91"
        )

    key = f"sms:{patient_id}"
    count = sessions.client.incr(key)
    if count == 1:
        sessions.client.expire(key, 3600)
    if count > 5:
        raise HTTPException(status_code=429, detail="Too many messages. Try later.")

    when = body.appointment_time.astimezone(clinic_zone())
    text = f"Your appointment on {when:%d %b %Y at %I:%M %p} is {body.status}."
    ok = sms.send_sms(number, text)
    audit.record("appointment_sms", allowed=ok, user_id=user.id, patient_id=patient_id)
    if not ok:
        raise HTTPException(status_code=502, detail="Message could not be sent")
    return {"mode": sms.mode(), "sent_to": sms.mask(number), "message": text}
