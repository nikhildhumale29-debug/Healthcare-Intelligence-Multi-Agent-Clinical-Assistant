"""Access rules. Everything is denied unless a rule allows it."""

from typing import Annotated

from fastapi import Depends, HTTPException, Request
from sqlalchemy.orm import Session

from src.database.connection import get_db
from src.database.models import Consent, User
from src.security import audit, sessions


def current_user(
    request: Request, db: Annotated[Session, Depends(get_db)]
) -> User:
    user_id = sessions.read_session(request.cookies.get(sessions.COOKIE_NAME))
    user = db.get(User, user_id) if user_id else None
    if user is None or not user.active:
        raise HTTPException(status_code=401, detail="Please log in")
    return user


CurrentUser = Annotated[User, Depends(current_user)]


def require_professional(user: CurrentUser) -> User:
    allowed = user.role == "professional"
    audit.record("list_patients", allowed=allowed, user_id=user.id)
    if not allowed:
        raise HTTPException(status_code=403, detail="Not allowed")
    return user


def require_patient_access(
    patient_id: int,
    user: CurrentUser,
    db: Annotated[Session, Depends(get_db)],
) -> User:
    """Patients read only themselves; professionals need the patient's consent."""
    if user.role == "professional":
        consent = db.get(Consent, patient_id)
        allowed = consent is None or consent.sharing_allowed
    else:
        allowed = user.role == "patient" and user.patient_id == patient_id
    audit.record(
        "read_patient", allowed=allowed, user_id=user.id, patient_id=patient_id
    )
    if not allowed:
        raise HTTPException(status_code=403, detail="Not allowed")
    return user
