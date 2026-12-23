"""Appointment notice tests. No email is really sent."""

from datetime import datetime, timedelta, timezone

from src.security import reset, sessions


def _body(days: int) -> dict:
    when = datetime.now(timezone.utc) + timedelta(days=days)
    return {"appointment_time": when.isoformat(), "status": "rescheduled"}


def test_notice_goes_to_the_patients_own_email(
    make_client, two_patient_ids, monkeypatch
) -> None:
    pid = two_patient_ids[1]
    sessions.client.delete(f"notices:{pid}")  # reset the hourly limit
    outbox: list = []
    monkeypatch.setattr(reset, "deliver", lambda m: outbox.append(m) or True)
    patient = make_client("patient", pid)
    doctor = make_client("professional")
    email = patient.get("/api/v1/auth/me").json()["email"]
    url = f"/api/v1/patients/{pid}/appointment-notice"

    assert patient.post(url, json=_body(3)).status_code == 403
    assert doctor.post(url, json=_body(-1)).status_code == 422
    assert outbox == []
    assert doctor.post(url, json=_body(3)).status_code == 200
    assert email in [m["To"] for m in outbox]
    assert make_client("admin").post(url, json=_body(4)).status_code == 200
