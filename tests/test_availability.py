"""Doctor hours tests. No email is really sent."""

from datetime import datetime, time, timedelta

from sqlalchemy import delete

from src.database.connection import SessionLocal
from src.database.models import Appointment
from src.healthcare.shifts import clinic_zone, today
from src.security import reset

URL = "/api/v1/admin"


def test_hours_are_shown_and_limit_bookings(
    make_client, two_patient_ids, monkeypatch
) -> None:
    monkeypatch.setattr(reset, "deliver", lambda message: True)
    doctor = make_client("professional")
    email = doctor.get("/api/v1/auth/me").json()["email"]
    admin = make_client("admin")
    people = admin.get(f"{URL}/dashboard").json()["professionals"]
    doctor_id = next(p["id"] for p in people if p["email"] == email)
    day = today() + timedelta(days=2)
    hours = {
        "professional_id": doctor_id,
        "first_day": day.isoformat(),
        "days": 1,
        "start_time": "14:00",
        "end_time": "20:00",
    }

    def booking(hour: int) -> dict:
        start = datetime.combine(day, time(hour), tzinfo=clinic_zone())
        return {
            "professional_id": doctor_id,
            "patient_id": two_patient_ids[1],
            "start_time": start.isoformat(),
        }

    try:
        assert doctor.get(f"{URL}/availability").status_code == 403
        assert admin.put(f"{URL}/availability", json=hours).status_code == 204

        days = admin.get(f"{URL}/availability").json()["days"]
        shown = [d for d in days[2]["doctors"] if d["id"] == doctor_id]
        assert len(days) == 11
        assert (shown[0]["start"], shown[0]["end"]) == ("14:00", "20:00")

        outside = admin.post(f"{URL}/appointments", json=booking(10))
        inside = admin.post(f"{URL}/appointments", json=booking(15))
        assert outside.status_code == 409
        assert inside.status_code == 201
    finally:
        with SessionLocal() as db, db.begin():
            db.execute(
                delete(Appointment).where(Appointment.professional_id == doctor_id)
            )
