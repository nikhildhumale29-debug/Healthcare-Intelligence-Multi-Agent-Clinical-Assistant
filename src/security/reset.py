"""Single-use password reset links, sent by email."""

import hashlib
import logging
import os
import secrets
import smtplib
from email.message import EmailMessage

from src.security.mail_settings import current_sender
from src.security.sessions import client

LOGGER = logging.getLogger("reset")

LINK_SECONDS = 15 * 60
INVITE_SECONDS = 24 * 60 * 60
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


def create_token(user_id: int, seconds: int = LINK_SECONDS) -> str:
    """Make a new token and cancel the user's earlier one."""
    token = secrets.token_urlsafe(32)
    key = f"reset:{_digest(token)}"
    old = client.getset(f"reset_user:{user_id}", key)
    if old:
        client.delete(old)
    client.expire(f"reset_user:{user_id}", seconds)
    client.set(key, user_id, ex=seconds)
    return token


def revoke_token(user_id: int) -> None:
    """Cancel a link that was emailed earlier."""
    old = client.getdel(f"reset_user:{user_id}")
    if old:
        client.delete(old)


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
    deliver(message)


def send_invite_email(to: str, token: str) -> None:
    """First-time link for a new or changed professional account."""
    base = os.getenv("APP_URL", "http://127.0.0.1:3000")
    message = EmailMessage()
    message["Subject"] = "Set your password"
    message["From"] = os.getenv("SMTP_FROM", "no-reply@healthcare.local")
    message["To"] = to
    message.set_content(
        "An administrator set up your account. This link works once, for 24 "
        f"hours:\n\n{base}/reset-password#token={token}"
    )
    deliver(message)


def deliver(message: EmailMessage) -> bool:
    """Send one email. Returns False if the mail server failed."""
    sender = current_sender()
    if sender:  # the address the admin selected
        del message["From"]
        message["From"] = sender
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
        LOGGER.error("Email failed: %s", type(exc).__name__)
        return False
    return True
