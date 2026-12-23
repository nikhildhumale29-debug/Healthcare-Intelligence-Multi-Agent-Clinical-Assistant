"""API tests. They need PostgreSQL, Redis and loaded data."""

from fastapi.testclient import TestClient

from src.api.main import app


def test_health() -> None:
    response = TestClient(app).get("/api/v1/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_patient_data_needs_login() -> None:
    client = TestClient(app)

    assert client.get("/api/v1/patients").status_code == 401
    assert client.get("/api/v1/patients/1/observations").status_code == 401


def test_professional_can_read_records(make_client) -> None:
    client = make_client("professional")

    body = client.get("/api/v1/patients", params={"limit": 5}).json()
    patient_id = body["items"][0]["id"]
    observations = client.get(f"/api/v1/patients/{patient_id}/observations")

    assert len(body["items"]) == 5
    assert "identifier" not in body["items"][0]
    assert observations.json()["total"] > 0
    assert client.get("/api/v1/patients/999999999").status_code == 404
    assert client.get("/api/v1/patients", params={"limit": 1000}).status_code == 422


def test_patient_sees_only_own_record(make_client, two_patient_ids) -> None:
    own, other = two_patient_ids
    client = make_client("patient", own)

    assert client.get(f"/api/v1/patients/{own}").status_code == 200
    assert client.get(f"/api/v1/patients/{other}").status_code == 403
    assert client.get("/api/v1/patients").status_code == 403


def test_admin_cannot_read_clinical_data(make_client, two_patient_ids) -> None:
    client = make_client("admin")

    response = client.get(f"/api/v1/patients/{two_patient_ids[0]}")

    assert response.status_code == 403


def test_logout_ends_the_session(make_client) -> None:
    client = make_client("professional")
    token = client.cookies.get("session")

    assert client.post("/api/v1/auth/logout").status_code == 204
    client.cookies.set("session", token)
    assert client.get("/api/v1/auth/me").status_code == 401


def test_cross_site_post_is_blocked() -> None:
    response = TestClient(app).post(
        "/api/v1/auth/login",
        json={"email": "a@example.com", "password": "x"},
        headers={"Origin": "https://evil.example"},
    )

    assert response.status_code == 403
