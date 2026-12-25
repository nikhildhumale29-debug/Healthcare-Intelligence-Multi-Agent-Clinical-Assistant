"""Send a text message. Test mode (the default) only writes it to the log."""

import logging
import os

import httpx

LOGGER = logging.getLogger("sms")


def mode() -> str:
    return os.getenv("SMS_MODE") or "test"


def mask(number: str) -> str:
    return "*" * (len(number) - 4) + number[-4:]


def send_sms(number: str, text: str) -> bool:
    if mode() == "test":
        LOGGER.warning("TEST SMS to %s: %s", mask(number), text)
        return True

    # Real messages go only to numbers you have listed yourself.
    allowed = os.getenv("SMS_ALLOWED_NUMBERS", "").replace(" ", "").split(",")
    if mode() != "twilio" or number not in allowed:
        LOGGER.error("SMS refused for %s", mask(number))
        return False

    sid = os.getenv("TWILIO_ACCOUNT_SID", "")
    try:
        response = httpx.post(
            f"https://api.twilio.com/2010-04-01/Accounts/{sid}/Messages.json",
            auth=(sid, os.getenv("TWILIO_AUTH_TOKEN", "")),
            data={"To": number, "From": os.getenv("TWILIO_FROM", ""), "Body": text},
            timeout=20,
        )
        response.raise_for_status()
    except httpx.HTTPError as exc:
        LOGGER.error("SMS failed: %s", type(exc).__name__)
        return False
    return True
