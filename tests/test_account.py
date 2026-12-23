"""A doctor's own account changes. No email is really sent."""

import secrets

from src.security import reset

URL = "/api/v1/account"
ME = "/api/v1/auth/me"


def test_doctor_changes_email_and_password(
    make_client, password, monkeypatch
) -> None:
    monkeypatch.setattr(reset, "deliver", lambda message: True)
    doctor = make_client("professional")
    email = f"new-{secrets.token_hex(6)}@example.com"
    new_password = "changed-password-" + secrets.token_hex(6)
    admin_body = {"current_password": password, "new_password": new_password}

    wrong = {"current_password": "wrong-password", "email": email}
    assert doctor.put(f"{URL}/email", json=wrong).status_code == 400
    assert make_client("admin").put(
        f"{URL}/password", json=admin_body
    ).status_code == 403

    right = {"current_password": password, "email": email}
    assert doctor.put(f"{URL}/email", json=right).status_code == 204
    assert doctor.get(ME).status_code == 401

    login = {"email": email, "password": password}
    assert doctor.post("/api/v1/auth/login", json=login).status_code == 200
    assert doctor.put(f"{URL}/password", json=admin_body).status_code == 204

    login["password"] = new_password
    assert doctor.post("/api/v1/auth/login", json=login).status_code == 200
