"""The message format shared by the producer and the consumer."""

import os
import uuid
from datetime import datetime, timezone
from typing import Literal

from pydantic import BaseModel, Field

TOPIC = "vital-readings"
UNITS = {"heart_rate": "bpm", "oxygen_saturation": "%"}


def bootstrap_servers() -> str:
    return os.getenv("KAFKA_BOOTSTRAP", "127.0.0.1:9092")


class Reading(BaseModel):
    event_id: str = Field(default_factory=lambda: str(uuid.uuid4()), max_length=36)
    patient_id: int = Field(gt=0, le=2_147_483_647)
    metric: Literal["heart_rate", "oxygen_saturation"]
    value: float = Field(ge=0, le=300, allow_inf_nan=False)
    recorded_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
