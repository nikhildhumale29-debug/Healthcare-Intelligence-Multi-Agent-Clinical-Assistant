"""Read readings from Kafka and save them to PostgreSQL."""

import logging

from confluent_kafka import Consumer
from pydantic import ValidationError
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import IntegrityError

from src.database.connection import SessionLocal
from src.database.models import LiveReading
from src.streaming.events import TOPIC, UNITS, Reading, bootstrap_servers

LOGGER = logging.getLogger("consumer")


def store(raw: bytes) -> bool:
    """Save one message. Returns False if the message is unusable."""
    try:
        reading = Reading.model_validate_json(raw)
        with SessionLocal() as db, db.begin():
            db.execute(
                insert(LiveReading)
                .values(**reading.model_dump(), unit=UNITS[reading.metric])
                # A message delivered twice is saved once.
                .on_conflict_do_nothing(index_elements=["event_id"])
            )
    except (ValidationError, IntegrityError) as exc:
        LOGGER.warning("Skipped a bad message: %s", type(exc).__name__)
        return False
    return True


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    consumer = Consumer({
        "bootstrap.servers": bootstrap_servers(),
        "group.id": "live-readings",
        "auto.offset.reset": "earliest",
        "enable.auto.commit": False,
    })
    consumer.subscribe([TOPIC])
    try:
        while True:
            message = consumer.poll(1.0)
            if message is None:
                continue
            if message.error():
                LOGGER.warning("Kafka: %s", message.error())
                continue
            store(message.value())
            # Commit only after saving, so nothing is lost on a crash.
            consumer.commit(message=message, asynchronous=False)
    finally:
        consumer.close()


if __name__ == "__main__":
    main()
