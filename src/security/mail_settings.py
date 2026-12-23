"""Which address the app's emails are sent from."""

import os

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from src.database.connection import SessionLocal
from src.database.models import AppSetting, User

KEY = "sender_email"


def choices(db: Session) -> list[str]:
    """The default, any SENDER_EMAILS in .env, and the admins' addresses."""
    listed = [os.getenv("SMTP_FROM") or "no-reply@healthcare.local"]
    listed += os.getenv("SENDER_EMAILS", "").split(",")
    listed += db.scalars(
        select(User.email).where(User.role == "admin", User.active.is_(True))
    )
    return list(dict.fromkeys(e.strip() for e in listed if e.strip()))


def current_sender() -> str | None:
    try:
        with SessionLocal() as db:
            row = db.get(AppSetting, KEY)
            return row.value if row else None
    except SQLAlchemyError:
        return None  # keep the message's own sender
