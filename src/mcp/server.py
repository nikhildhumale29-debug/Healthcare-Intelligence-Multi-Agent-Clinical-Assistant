"""MCP server: lets an AI app use the assistant through its normal API.

It logs in as one user, so roles, patient consent and the audit log apply.
Whatever a tool returns is given to the AI app's model: synthetic data only.
"""

import os
from typing import Any, Literal
from urllib.parse import urlparse

import httpx
from mcp.server import MCPServer

server = MCPServer("healthcare-assistant")
_token: str | None = None

Section = Literal[
    "conditions",
    "observations",
    "encounters",
    "items/medications",
    "items/allergies",
    "items/procedures",
    "items/immunizations",
]


def base_url() -> str:
    url = os.getenv("API_URL", "http://127.0.0.1:3000")
    # The password and records are sent without HTTPS, so stay on this laptop.
    if urlparse(url).hostname not in ("127.0.0.1", "localhost"):
        raise ValueError("API_URL must point to this computer")
    return f"{url}/api/v1"


def _login(client: httpx.Client) -> str:
    response = client.post(
        "/auth/login",
        json={
            "email": os.environ["MCP_EMAIL"],
            "password": os.environ["MCP_PASSWORD"],
        },
    )
    response.raise_for_status()
    return response.cookies["session"]


def call(method: str, path: str, **kwargs: Any) -> Any:
    global _token
    with httpx.Client(base_url=base_url(), timeout=120, trust_env=False) as client:
        for attempt in (1, 2):
            _token = _token or _login(client)
            response = client.request(
                method, path, headers={"Cookie": f"session={_token}"}, **kwargs
            )
            if response.status_code != 401 or attempt == 2:
                break
            _token = None  # The session expired; log in again.
    if response.is_error:
        raise RuntimeError(f"Request refused ({response.status_code})")
    return response.json()


@server.tool()
def list_patients(limit: int = 20, offset: int = 0) -> Any:
    """List patients the signed-in professional may see."""
    return call("GET", "/patients", params={"limit": limit, "offset": offset})


@server.tool()
def get_record(
    patient_id: int, section: Section, limit: int = 20, offset: int = 0
) -> Any:
    """Read one section of a patient's record, newest first."""
    return call(
        "GET",
        f"/patients/{int(patient_id)}/{section}",
        params={"limit": limit, "offset": offset},
    )


@server.tool()
def ask_about_patient(patient_id: int, question: str) -> Any:
    """Ask the assistant a question about one patient's record."""
    return call(
        "POST", f"/patients/{int(patient_id)}/ask", json={"question": question}
    )


@server.tool()
def send_appointment_update(
    patient_id: int,
    appointment_time: str,
    status: Literal["scheduled", "rescheduled", "cancelled"],
    note: str = "",
) -> Any:
    """Email a patient about an appointment. This really sends an email.

    Confirm the patient, time and status with the user before calling.
    appointment_time is ISO 8601 with offset, e.g. 2027-01-05T10:30:00+05:30.
    """
    return call(
        "POST",
        f"/patients/{int(patient_id)}/appointment-notice",
        json={
            "appointment_time": appointment_time,
            "status": status,
            "note": note,
        },
    )


@server.tool()
def send_appointment_sms(
    patient_id: int,
    appointment_time: str,
    status: Literal["scheduled", "rescheduled", "cancelled"],
) -> Any:
    """Text a patient about an appointment. This may send a real message.

    Confirm the patient, time and status with the user before calling.
    appointment_time is ISO 8601 with offset, e.g. 2027-01-05T10:30:00+05:30.
    """
    return call(
        "POST",
        f"/patients/{int(patient_id)}/appointment-sms",
        json={"appointment_time": appointment_time, "status": status},
    )


if __name__ == "__main__":
    server.run()
