"""Send SIMULATED heart rate and oxygen readings to Kafka."""

import argparse
import random
import time

from confluent_kafka import Producer

from src.streaming.events import TOPIC, Reading, bootstrap_servers


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--patient", type=int, default=1)
    parser.add_argument("--count", type=int, default=30)
    args = parser.parse_args()

    producer = Producer({"bootstrap.servers": bootstrap_servers()})
    for number in range(args.count):
        for metric, low, high in (
            ("heart_rate", 60, 100),
            ("oxygen_saturation", 94, 100),
        ):
            reading = Reading(
                patient_id=args.patient,
                metric=metric,
                value=random.randint(low, high),
            )
            # The patient id as key keeps one patient's readings in order.
            producer.produce(
                TOPIC, key=str(args.patient), value=reading.model_dump_json()
            )
        if producer.flush(10):
            raise SystemExit("Kafka did not accept the message")
        print(f"Sent reading {number + 1}/{args.count}", flush=True)
        time.sleep(2)


if __name__ == "__main__":
    main()
