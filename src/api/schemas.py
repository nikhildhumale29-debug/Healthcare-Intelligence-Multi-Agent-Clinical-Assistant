"""Response shapes returned by the API."""

from datetime import date, datetime
from typing import Generic, TypeVar

from pydantic import BaseModel, ConfigDict

Item = TypeVar("Item")


class FromModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class PatientOut(FromModel):
    id: int
    display_name: str | None
    gender: str | None
    birth_date: date | None


class EncounterOut(FromModel):
    id: int
    status: str
    encounter_class: str | None
    start_time: datetime | None
    end_time: datetime | None


class ObservationOut(FromModel):
    id: int
    encounter_id: int | None
    code: str
    display_name: str | None
    value_numeric: float | None
    value_text: str | None
    unit: str | None
    status: str
    effective_time: datetime | None


class ConditionOut(FromModel):
    id: int
    encounter_id: int | None
    code: str
    display_name: str | None
    clinical_status: str | None
    verification_status: str | None
    onset_time: datetime | None


class ItemOut(FromModel):
    id: int
    code: str | None
    display_name: str | None
    status: str | None
    event_time: datetime | None


class LiveOut(FromModel):
    id: int
    metric: str
    value: float
    unit: str
    recorded_at: datetime


class Page(BaseModel, Generic[Item]):
    total: int
    limit: int
    offset: int
    items: list[Item]
