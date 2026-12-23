"""A doctor changes their own login email or password."""

import os
from email.message import EmailMessage

from fastapi import APIRouter, BackgroundTasks, HTTPException, Response
from pydantic import BaseModel, Field
from sqlalchemy import select

from src.api.admin import Db
from src.database.models import User
from src.security import audit, reset, sessions
from src.security.access import CurrentUser
from src.security.passwords import hash_password, verify_password

router = APIRouter(prefix="/account", tags=["account"])


class EmailChange(BaseModel):
    current_password: str = Field(min_length=1, max_length=128)
    email: str = Field(max_length=254, pattern=r"^\s*[^@\s]+@[^@\s]+\.[^@\s]+\s*$")


class PasswordChange(BaseModel):
    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=12, max_length=128)


def _confirm(user: User, password: str) -> None:
    """Only a doctor who knows the current password may continue."""
    if user.role != "professional":
        raise HTTPException(status_code=403, detail="Not allowed")
    attempts_key = f"account:{user.id}"
    if not sessions.login_allowed(attempts_key):
        raise HTTPException(status_code=429, detail="Too many attempts. Try later.")
    if not verify_password(password, user.password_hash):
        audit.record("account_change", allowed=False, user_id=user.id)
        raise HTTPException(status_code=400, detail="Current password is wrong")
    sessions.clear_login_attempts(attempts_key)


def _sign_out_everywhere(user: User, response: Response, action: str) -> None:
    reset.revoke_token(user.id)  # earlier emailed links stop working
    sessions.delete_user_sessions(user.id)
    response.delete_cookie(sessions.COOKIE_NAME)
    audit.record(action, allowed=True, user_id=user.id)


def _notice(to: str, what: str) -> EmailMessage:
    message = EmailMessage()
    message["Subject"] = f"Your login {what} was changed"
    message["From"] = os.getenv("SMTP_FROM", "no-reply@healthcare.local")
    message["To"] = to
    message.set_content(
        f"Your login {what} was changed. If this was not you, tell your admin."
    )
    return message


@router.put("/email", status_code=204)
def change_email(
    body: EmailChange,
    response: Response,
    tasks: BackgroundTasks,
    user: CurrentUser,
    db: Db,
):
    _confirm(user, body.current_password)
    email = body.email.strip().lower()
    if db.scalar(select(User.id).where(User.email == email, User.id != user.id)):
        raise HTTPException(status_code=409, detail="Email is already used")
    old_email = user.email
    user.email = email
    db.commit()
    _sign_out_everywhere(user, response, "email_changed")
    tasks.add_task(reset.deliver, _notice(old_email, "email"))


@router.put("/password", status_code=204)
def change_password(
    body: PasswordChange,
    response: Response,
    tasks: BackgroundTasks,
    user: CurrentUser,
    db: Db,
):
    _confirm(user, body.current_password)
    user.password_hash = hash_password(body.new_password)
    db.commit()
    _sign_out_everywhere(user, response, "password_changed")
    tasks.add_task(reset.deliver, _notice(user.email, "password"))
