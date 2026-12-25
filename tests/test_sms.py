"""SMS tests. Nothing is really sent."""

from datetime import datetime, timedelta, timezone

from src.database.connection import SessionLocal
from src.database.models import Patient
from src.security import sessions


def test_only_staff_can_text_a_patient(
    make_client, two_patient_ids, monkeypatch
) -> None:
    monkeypatch.setenv("SMS_MODE", "test")
    pid = two_patient_ids[1]
    sessions.client.delete(f"sms:{pid}")
    with SessionLocal() as db, db.begin():
        patient = db.get(Patient, pid)
        before = patient.phone
        patient.phone = "+91 00000 00000"

    when = datetime.now(timezone.utc) + timedelta(days=2)
    body = {"appointment_time": when.isoformat(), "status": "scheduled"}
    url = f"/api/v1/patients/{pid}/appointment-sms"

    try:
        assert make_client("patient", pid).post(url, json=body).status_code == 403
        sent = make_client("admin").post(url, json=body)
        assert sent.status_code == 200
        assert sent.json()["sent_to"].endswith("0000")
    finally:
        with SessionLocal() as db, db.begin():
            db.get(Patient, pid).phone = before
