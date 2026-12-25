"""Removing a doctor who has left. No email is really sent."""

from sqlalchemy import select

from src.database.connection import SessionLocal
from src.database.models import User
from src.security import reset


def test_admin_removes_and_restores_a_doctor(
    make_client, password, monkeypatch
) -> None:
    monkeypatch.setattr(reset, "send_invite_email", lambda to, token: None)
    doctor = make_client("professional")
    admin = make_client("admin")
    email = doctor.get("/api/v1/auth/me").json()["email"]
    with SessionLocal() as db:
        doctor_id = db.scalar(select(User.id).where(User.email == email))
    url = f"/api/v1/admin/professionals/{doctor_id}"

    assert doctor.delete(url).status_code == 403
    assert admin.delete(url).json() == {"cancelled": 0}

    # The open session ends and logging in again is refused.
    assert doctor.get("/api/v1/auth/me").status_code == 401
    login = doctor.post(
        "/api/v1/auth/login", json={"email": email, "password": password}
    )
    assert login.status_code == 401

    assert admin.post(f"{url}/restore").status_code == 204
    with SessionLocal() as db:
        assert db.get(User, doctor_id).active
