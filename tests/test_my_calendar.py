"""A doctor sees only their own appointments."""

from datetime import datetime, timedelta, timezone

from sqlalchemy import delete

from src.database.connection import SessionLocal
from src.database.models import Appointment

URL = "/api/v1/my/calendar"


def test_calendar_shows_only_own_appointments(make_client, two_patient_ids) -> None:
    first = make_client("professional")
    second = make_client("professional")
    email = first.get("/api/v1/auth/me").json()["email"]
    admin = make_client("admin")
    people = admin.get("/api/v1/admin/dashboard").json()["professionals"]
    doctor_id = next(p["id"] for p in people if p["email"] == email)

    with SessionLocal() as db, db.begin():
        item = Appointment(
            professional_id=doctor_id,
            patient_id=two_patient_ids[1],
            start_time=datetime.now(timezone.utc) + timedelta(days=3),
            status="scheduled",
        )
        db.add(item)

    try:
        mine = first.get(URL).json()["appointments"]
        assert [a["id"] for a in mine] == [item.id]
        assert second.get(URL).json()["appointments"] == []
        assert admin.get(URL).status_code == 403
    finally:
        with SessionLocal() as db, db.begin():
            db.execute(delete(Appointment).where(Appointment.id == item.id))
