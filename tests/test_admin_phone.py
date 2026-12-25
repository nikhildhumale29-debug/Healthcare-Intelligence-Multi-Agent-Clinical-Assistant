"""Admin adds and removes a patient's phone number."""

from src.database.connection import SessionLocal
from src.database.models import Patient


def test_admin_adds_and_removes_a_phone(make_client, two_patient_ids) -> None:
    pid = two_patient_ids[0]
    with SessionLocal() as db:
        before = db.get(Patient, pid).phone
    admin = make_client("admin")
    url = f"/api/v1/admin/patients/{pid}/phone"

    def saved() -> str | None:
        with SessionLocal() as db:
            return db.get(Patient, pid).phone

    try:
        patient = make_client("patient", pid)
        assert patient.put(url, json={"phone": "+910000000000"}).status_code == 403
        assert admin.put(url, json={"phone": "12345"}).status_code == 422
        assert admin.put(url, json={"phone": "+91 00000 00000"}).status_code == 204
        assert saved() == "+910000000000"
        assert admin.put(url, json={"phone": None}).status_code == 204
        assert saved() is None
    finally:
        with SessionLocal() as db, db.begin():
            db.get(Patient, pid).phone = before
