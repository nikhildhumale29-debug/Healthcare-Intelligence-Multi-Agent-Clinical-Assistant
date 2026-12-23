"""Consent tests. They need PostgreSQL, Redis and loaded data."""

import pytest

from src.database.connection import SessionLocal
from src.database.models import Consent


@pytest.fixture
def patient_id(two_patient_ids):
    """Use the second patient and put their choice back afterwards."""
    pid = two_patient_ids[1]
    with SessionLocal() as db:
        row = db.get(Consent, pid)
        before = row.sharing_allowed if row else None

    yield pid

    with SessionLocal() as db, db.begin():
        row = db.get(Consent, pid)
        if before is None:
            if row:
                db.delete(row)
        else:
            row.sharing_allowed = before


def test_withdrawn_consent_blocks_professionals(make_client, patient_id) -> None:
    patient = make_client("patient", patient_id)
    doctor = make_client("professional")
    url = f"/api/v1/patients/{patient_id}"

    patient.put(f"{url}/consent", json={"sharing_allowed": True})
    before = doctor.get("/api/v1/patients").json()["total"]
    changed = patient.put(f"{url}/consent", json={"sharing_allowed": False})

    assert changed.status_code == 200
    assert doctor.get(url).status_code == 403
    assert doctor.get(f"{url}/conditions").status_code == 403
    assert doctor.get("/api/v1/patients").json()["total"] == before - 1
    assert patient.get(url).status_code == 200


def test_professional_cannot_change_consent(make_client, patient_id) -> None:
    doctor = make_client("professional")

    response = doctor.put(
        f"/api/v1/patients/{patient_id}/consent", json={"sharing_allowed": True}
    )

    assert response.status_code == 403
