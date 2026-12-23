"""Adding a doctor. No email is really sent."""

import secrets

from fastapi.testclient import TestClient
from sqlalchemy import delete

from src.api.main import app
from src.database.connection import SessionLocal
from src.database.models import User
from src.security import reset


def test_admin_adds_a_doctor_who_sets_a_password(make_client, monkeypatch) -> None:
    outbox: list[tuple[str, str]] = []
    monkeypatch.setattr(
        reset, "send_invite_email", lambda to, token: outbox.append((to, token))
    )
    admin = make_client("admin")
    email = f"doctor-{secrets.token_hex(6)}@example.com"
    body = {"email": email, "full_name": "Test Doctor"}
    url = "/api/v1/admin/professionals"

    try:
        assert make_client("professional").post(url, json=body).status_code == 403
        assert admin.post(url, json=body).status_code == 201
        assert admin.post(url, json=body).status_code == 409

        visitor = TestClient(app, base_url="https://testserver")
        password = "doctor-password-" + secrets.token_hex(6)
        link = {"token": outbox[0][1], "password": password}
        login = {"email": email, "password": password}
        used = visitor.post("/api/v1/auth/reset-password", json=link)
        assert used.status_code == 204
        assert visitor.post("/api/v1/auth/login", json=login).status_code == 200
    finally:
        with SessionLocal() as db, db.begin():
            db.execute(delete(User).where(User.email == email))
