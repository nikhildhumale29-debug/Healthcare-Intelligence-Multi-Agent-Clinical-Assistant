"""Only the patient can see or change their sharing choice."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, StrictBool
from sqlalchemy.orm import Session

from src.database.connection import get_db
from src.database.models import Consent, User
from src.security import audit
from src.security.access import CurrentUser

router = APIRouter(prefix="/patients", tags=["consent"])


class ConsentBody(BaseModel):
    sharing_allowed: StrictBool


def own_record(patient_id: int, user: CurrentUser) -> User:
    if user.role != "patient" or user.patient_id != patient_id:
        audit.record(
            "consent_access", allowed=False, user_id=user.id, patient_id=patient_id
        )
        raise HTTPException(status_code=403, detail="Not allowed")
    return user


Owner = Annotated[User, Depends(own_record)]
Db = Annotated[Session, Depends(get_db)]


@router.get("/{patient_id}/consent", response_model=ConsentBody)
def read_consent(patient_id: int, user: Owner, db: Db):
    consent = db.get(Consent, patient_id)
    return ConsentBody(
        sharing_allowed=consent is None or consent.sharing_allowed
    )


@router.put("/{patient_id}/consent", response_model=ConsentBody)
def change_consent(patient_id: int, body: ConsentBody, user: Owner, db: Db):
    consent = db.get(Consent, patient_id)
    if consent is None:
        db.add(Consent(patient_id=patient_id, sharing_allowed=body.sharing_allowed))
    else:
        consent.sharing_allowed = body.sharing_allowed
    action = "consent_granted" if body.sharing_allowed else "consent_withdrawn"
    audit.record(action, allowed=True, user_id=user.id, patient_id=patient_id)
    db.commit()
    return body
