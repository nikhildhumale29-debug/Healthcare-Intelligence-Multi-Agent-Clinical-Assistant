"""Login, logout and current-user endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from src.database.connection import get_db
from src.database.models import User
from src.security import audit, breakglass, sessions
from src.security.access import CurrentUser
from src.security.passwords import verify_password

router = APIRouter(prefix="/auth", tags=["auth"])


class LoginIn(BaseModel):
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=1, max_length=128)


class UserOut(BaseModel):
    email: str
    role: str
    patient_id: int | None


def _out(user: User) -> UserOut:
    return UserOut(email=user.email, role=user.role, patient_id=user.patient_id)


@router.post("/login", response_model=UserOut)
def login(
    body: LoginIn, response: Response, db: Annotated[Session, Depends(get_db)]
):
    email = body.email.strip().lower()
    if not sessions.login_allowed(email):
        raise HTTPException(status_code=429, detail="Too many attempts. Try later.")

    user = db.scalar(select(User).where(User.email == email))
    ok = verify_password(body.password, user.password_hash if user else None)
    ok = ok and user.active
    audit.record("login", allowed=ok, user_id=user.id if user else None)
    if not ok:
        raise HTTPException(status_code=401, detail="Wrong email or password")

    sessions.clear_login_attempts(email)
    response.set_cookie(
        sessions.COOKIE_NAME,
        sessions.create_session(user.id),
        max_age=sessions.ABSOLUTE_SECONDS,
        httponly=True,
        secure=True,
        samesite="strict",
    )
    return _out(user)


@router.post("/logout", status_code=204)
def logout(request: Request, response: Response, user: CurrentUser):
    sessions.delete_session(request.cookies.get(sessions.COOKIE_NAME))
    breakglass.stop(user.id)
    audit.record("logout", allowed=True, user_id=user.id)
    response.delete_cookie(sessions.COOKIE_NAME)


@router.get("/me", response_model=UserOut)
def me(user: CurrentUser):
    return _out(user)
