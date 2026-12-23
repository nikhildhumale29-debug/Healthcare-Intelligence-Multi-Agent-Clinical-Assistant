"""Email a patient about an appointment. Professionals and admins only."""

import os
from datetime import datetime, timezone
from email.message import EmailMessage
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import AwareDatetime, BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from src.database.connection import get_db
from src.database.models import User
from src.security import audit, reset, sessions
from src.security.access import CurrentUser, require_patient_access

router = APIRouter(prefix="/patients", tags=["appointments"])

MAX_PER_HOUR = 5


class NoticeIn(BaseModel):
    appointment_time: AwareDatetime
    status: Literal["scheduled", "rescheduled", "cancelled"]
    note: str = Field(default="", max_length=300)


def _within_limit(patient_id: int) -> bool:
    key = f"notices:{patient_id}"
    count = sessions.client.incr(key)
    if count == 1:
        sessions.client.expire(key, 3600)
    return count <= MAX_PER_HOUR


def _message(to: str, body: NoticeIn, when: datetime) -> EmailMessage:
    message = EmailMessage()
    message["Subject"] = f"Your appointment is {body.status}"
    message["From"] = os.getenv("SMTP_FROM", "no-reply@healthcare.local")
    message["To"] = to
    message.set_content(
        f"Your appointment on {when:%d %B %Y at %H:%M} (UTC{when:%z}) "
        f"is {body.status}.\n\n{body.note}".strip()
    )
    return message


@router.post("/{patient_id}/appointment-notice")
def send_notice(
    patient_id: int,
    body: NoticeIn,
    user: CurrentUser,
    db: Annotated[Session, Depends(get_db)],
) -> dict[str, int]:
    if user.role not in ("professional", "admin"):
        raise HTTPException(status_code=403, detail="Not allowed")
    # A professional needs the patient's consent. An admin only handles the
    # appointment and never sees the medical record.
    if user.role == "professional":
        require_patient_access(patient_id, user, db)
    if body.appointment_time <= datetime.now(timezone.utc):
        raise HTTPException(status_code=422, detail="Time must be in the future")

    # The address always comes from the database, never from the request.
    emails = list(db.scalars(select(User.email).where(
        User.role == "patient",
        User.patient_id == patient_id,
        User.active.is_(True),
    )))
    if not emails:
        raise HTTPException(status_code=404, detail="Patient has no account")
    if not _within_limit(patient_id):
        raise HTTPException(status_code=429, detail="Too many notices. Try later.")

    sent = 0
    for email in emails:
        message = _message(email, body, body.appointment_time)
        message["Reply-To"] = user.email  # replies go to whoever sent it
        sent += reset.deliver(message)
    audit.record(
        "appointment_notice", allowed=True, user_id=user.id, patient_id=patient_id
    )
    if not sent:
        raise HTTPException(status_code=502, detail="Email could not be sent")
    return {"sent": sent}
