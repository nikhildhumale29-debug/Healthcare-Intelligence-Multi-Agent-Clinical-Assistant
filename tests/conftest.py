"""Shared fixtures. Imports are inside so other tests need no database."""

import secrets

import pytest

PASSWORD = "test-password-" + secrets.token_hex(8)


@pytest.fixture
def make_client():
    """Return a function that creates a user and a logged-in client."""
    from fastapi.testclient import TestClient

    from src.api.main import app
    from src.database.connection import SessionLocal
    from src.database.models import User
    from src.security.passwords import hash_password

    created: list[int] = []

    def make(role: str, patient_id: int | None = None) -> TestClient:
        email = f"test-{secrets.token_hex(6)}@example.com"
        with SessionLocal() as db, db.begin():
            user = User(
                email=email,
                role=role,
                patient_id=patient_id,
                password_hash=hash_password(PASSWORD),
            )
            db.add(user)
        created.append(user.id)
        client = TestClient(app, base_url="https://testserver")
        response = client.post(
            "/api/v1/auth/login", json={"email": email, "password": PASSWORD}
        )
        assert response.status_code == 200
        return client

    yield make

    with SessionLocal() as db, db.begin():
        for user_id in created:
            db.delete(db.get(User, user_id))


@pytest.fixture
def password() -> str:
    """The password of users made by make_client."""
    return PASSWORD


@pytest.fixture
def two_patient_ids():
    from sqlalchemy import select

    from src.database.connection import SessionLocal
    from src.database.models import Patient

    with SessionLocal() as db:
        return list(db.scalars(select(Patient.id).order_by(Patient.id).limit(2)))
