"""Forgot-password and reset-password endpoints."""

from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from src.database.connection import get_db
from src.database.models import User
from src.security import audit, reset, sessions
from src.security.passwords import hash_password

router = APIRouter(prefix="/auth", tags=["auth"])

Db = Annotated[Session, Depends(get_db)]


class ForgotIn(BaseModel):
    email: str = Field(min_length=3, max_length=254)


class ResetIn(BaseModel):
    token: str = Field(min_length=1, max_length=200)
    password: str = Field(min_length=12, max_length=128)


@router.post("/forgot-password", status_code=202)
def forgot_password(body: ForgotIn, tasks: BackgroundTasks, db: Db):
    email = body.email.strip().lower()
    if reset.request_allowed(email):
        user = db.scalar(select(User).where(User.email == email))
        if user and user.active:
            token = reset.create_token(user.id)
            tasks.add_task(reset.send_reset_email, user.email, token)
            audit.record("password_reset_requested", allowed=True, user_id=user.id)
    # Same reply for every address, so accounts cannot be discovered.
    return {"detail": "If that account exists, a reset link has been sent."}


@router.post("/reset-password", status_code=204)
def reset_password(body: ResetIn, db: Db):
    user_id = reset.use_token(body.token)
    user = db.get(User, user_id) if user_id else None
    if user is None or not user.active:
        raise HTTPException(status_code=400, detail="Link is invalid or expired")

    user.password_hash = hash_password(body.password)
    db.commit()
    sessions.delete_user_sessions(user.id)
    sessions.clear_login_attempts(user.email)
    audit.record("password_reset", allowed=True, user_id=user.id)
