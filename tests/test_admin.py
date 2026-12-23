"""Admin and appointment tests. No email is really sent."""

from datetime import datetime, timedelta, timezone

from sqlalchemy import delete

from src.database.connection import SessionLocal
from src.database.models import Appointment
from src.security import reset

URL = "/api/v1/admin"


def test_only_admin_sees_the_dashboard(make_client) -> None:
    assert make_client("professional").get(f"{URL}/dashboard").status_code == 403
    assert make_client("admin").get(f"{URL}/dashboard").status_code == 200


def test_book_reschedule_and_log(make_client, two_patient_ids, monkeypatch) -> None:
    monkeypatch.setattr(reset, "deliver", lambda message: True)
    doctor = make_client("professional")
    doctor_email = doctor.get("/api/v1/auth/me").json()["email"]
    admin = make_client("admin")
    people = admin.get(f"{URL}/dashboard").json()["professionals"]
    doctor_id = next(p["id"] for p in people if p["email"] == doctor_email)
    start = datetime.now(timezone.utc) + timedelta(days=30)
    booking = {
        "professional_id": doctor_id,
        "patient_id": two_patient_ids[1],
        "start_time": start.isoformat(),
    }

    try:
        created = admin.post(f"{URL}/appointments", json=booking)
        assert created.status_code == 201
        item = created.json()["id"]
        assert admin.post(f"{URL}/appointments", json=booking).status_code == 409

        change = {
            "action": "reschedule",
            "start_time": (start + timedelta(days=1)).isoformat(),
        }
        response = admin.patch(f"{URL}/appointments/{item}", json=change)
        assert response.status_code == 204

        log = admin.get(f"{URL}/dashboard").json()["log"]
        actions = [e["action"] for e in log if e["appointment_id"] == item]
        assert actions == ["rescheduled", "scheduled"]
    finally:
        with SessionLocal() as db, db.begin():
            db.execute(
                delete(Appointment).where(Appointment.professional_id == doctor_id)
            )
