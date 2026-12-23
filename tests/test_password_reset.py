"""Password reset tests. No email is really sent."""

import secrets

import pytest
from fastapi.testclient import TestClient

from src.api.main import app
from src.security import reset

URL = "/api/v1/auth"


@pytest.fixture
def outbox(monkeypatch):
    sent: list[tuple[str, str]] = []
    monkeypatch.setattr(
        reset, "send_reset_email", lambda to, token: sent.append((to, token))
    )
    return sent


def test_reset_changes_password_and_ends_sessions(make_client, outbox) -> None:
    client = make_client("professional")
    email = client.get(f"{URL}/me").json()["email"]
    new_password = "new-password-" + secrets.token_hex(8)
    visitor = TestClient(app, base_url="https://testserver")

    visitor.post(f"{URL}/forgot-password", json={"email": email})
    body = {"token": outbox[0][1], "password": new_password}

    assert visitor.post(f"{URL}/reset-password", json=body).status_code == 204
    assert client.get(f"{URL}/me").status_code == 401
    assert visitor.post(f"{URL}/reset-password", json=body).status_code == 400
    login = {"email": email, "password": new_password}
    assert visitor.post(f"{URL}/login", json=login).status_code == 200


def test_unknown_email_gets_the_same_reply(outbox) -> None:
    email = f"nobody-{secrets.token_hex(6)}@example.com"

    response = TestClient(app).post(f"{URL}/forgot-password", json={"email": email})

    assert response.status_code == 202
    assert outbox == []


def test_short_password_is_rejected() -> None:
    body = {"token": "x", "password": "short"}

    response = TestClient(app).post(f"{URL}/reset-password", json=body)

    assert response.status_code == 422
