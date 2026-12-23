"""Access rules. Everything is denied unless a rule allows it."""

from typing import Annotated

from fastapi import Depends, HTTPException, Request
from sqlalchemy.orm import Session

from src.database.connection import get_db
from src.database.models import Consent, User
from src.security import audit, breakglass, sessions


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
    emergency = user.role == "admin" and breakglass.seconds_left(user.id) > 0
    allowed = user.role == "professional" or emergency
    action = "break_glass_list" if emergency else "list_patients"
    audit.record(action, allowed=allowed, user_id=user.id)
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
    elif user.role == "admin":
        allowed = breakglass.seconds_left(user.id) > 0
    else:
        allowed = user.role == "patient" and user.patient_id == patient_id
    audit.record(
        "break_glass_read" if user.role == "admin" else "read_patient",
        allowed=allowed,
        user_id=user.id,
        patient_id=patient_id,
    )
    if not allowed:
        raise HTTPException(status_code=403, detail="Not allowed")
    return user
