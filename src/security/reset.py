"""Single-use password reset links, sent by email."""

import hashlib
import logging
import os
import secrets
import smtplib
from email.message import EmailMessage

from src.security.sessions import client

LOGGER = logging.getLogger("reset")

LINK_SECONDS = 15 * 60
MAX_REQUESTS = 3


def _digest(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


def request_allowed(email: str) -> bool:
    """Limit how often reset emails can be asked for one address."""
    key = f"reset_requests:{_digest(email)}"
    count = client.incr(key)
    if count == 1:
        client.expire(key, LINK_SECONDS)
    return count <= MAX_REQUESTS


def create_token(user_id: int) -> str:
    """Make a new token and cancel the user's earlier one."""
    token = secrets.token_urlsafe(32)
    key = f"reset:{_digest(token)}"
    old = client.getset(f"reset_user:{user_id}", key)
    if old:
        client.delete(old)
    client.expire(f"reset_user:{user_id}", LINK_SECONDS)
    client.set(key, user_id, ex=LINK_SECONDS)
    return token


def use_token(token: str) -> int | None:
    """Return the user id once; the token stops working immediately."""
    value = client.getdel(f"reset:{_digest(token)}")
    return int(value) if value else None


def send_reset_email(to: str, token: str) -> None:
    # The address comes from settings, never from the request.
    base = os.getenv("APP_URL", "http://127.0.0.1:3000")
    message = EmailMessage()
    message["Subject"] = "Reset your password"
    message["From"] = os.getenv("SMTP_FROM", "no-reply@healthcare.local")
    message["To"] = to
    # The token is after '#', so web servers never log it.
    message.set_content(
        "Open this link to set a new password. It works once, for 15 minutes.\n\n"
        f"{base}/reset-password#token={token}\n\n"
        "If you did not ask for this, ignore this email."
    )
    host = os.getenv("SMTP_HOST", "127.0.0.1")
    port = int(os.getenv("SMTP_PORT", "1025"))
    user = os.getenv("SMTP_USER")
    try:
        with smtplib.SMTP(host, port, timeout=10) as smtp:
            if user:  # A real mail server: encrypt, then log in.
                smtp.starttls()
                smtp.login(user, os.getenv("SMTP_PASSWORD", ""))
            smtp.send_message(message)
    except (OSError, smtplib.SMTPException) as exc:
        LOGGER.error("Reset email failed: %s", type(exc).__name__)
