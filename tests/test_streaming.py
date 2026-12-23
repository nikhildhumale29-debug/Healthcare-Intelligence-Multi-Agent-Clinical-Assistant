"""Streaming tests. They need PostgreSQL and Redis, but not Kafka."""

from sqlalchemy import delete, func, select

from src.database.connection import SessionLocal
from src.database.models import LiveReading
from src.streaming.consumer import store
from src.streaming.events import Reading


def test_bad_message_is_skipped() -> None:
    assert store(b'{"patient_id": 1, "metric": "unknown", "value": 5}') is False


def test_duplicate_is_saved_once_and_access_is_checked(
    make_client, two_patient_ids
) -> None:
    own, other = two_patient_ids
    reading = Reading(patient_id=own, metric="heart_rate", value=72)
    message = reading.model_dump_json().encode()
    same = LiveReading.event_id == reading.event_id

    try:
        assert store(message) and store(message)
        with SessionLocal() as db:
            assert db.scalar(select(func.count(LiveReading.id)).where(same)) == 1

        client = make_client("patient", own)
        assert client.get(f"/api/v1/patients/{own}/live").status_code == 200
        assert client.get(f"/api/v1/patients/{other}/live").status_code == 403
    finally:
        with SessionLocal() as db, db.begin():
            db.execute(delete(LiveReading).where(same))
