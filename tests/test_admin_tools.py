"""Emergency access and sender choice tests."""

from src.database.connection import SessionLocal
from src.database.models import AppSetting

URL = "/api/v1/admin"
KEY = "test-emergency-key-123456"
REASON = "Testing emergency access"


def test_emergency_access_needs_the_key_and_can_be_stopped(
    make_client, two_patient_ids, monkeypatch
) -> None:
    monkeypatch.setenv("BREAK_GLASS_KEY", KEY)
    admin = make_client("admin")
    record = f"/api/v1/patients/{two_patient_ids[0]}"

    wrong = {"key": "wrong", "reason": REASON}
    assert admin.post(f"{URL}/emergency", json=wrong).status_code == 403
    assert admin.get(record).status_code == 403

    right = {"key": KEY, "reason": REASON}
    assert admin.post(f"{URL}/emergency", json=right).status_code == 200
    assert admin.get(record).status_code == 200

    assert admin.delete(f"{URL}/emergency").status_code == 204
    assert admin.get(record).status_code == 403


def test_sender_must_be_a_listed_address(make_client) -> None:
    admin = make_client("admin")
    with SessionLocal() as db:
        row = db.get(AppSetting, "sender_email")
        before = row.value if row else None

    try:
        choices = admin.get(f"{URL}/sender").json()["choices"]
        bad = admin.put(f"{URL}/sender", json={"sender": "other@example.com"})
        good = admin.put(f"{URL}/sender", json={"sender": choices[0]})

        assert bad.status_code == 422
        assert good.status_code == 204
    finally:
        with SessionLocal() as db, db.begin():
            row = db.get(AppSetting, "sender_email")
            if before is None:
                if row:
                    db.delete(row)
            else:
                row.value = before
