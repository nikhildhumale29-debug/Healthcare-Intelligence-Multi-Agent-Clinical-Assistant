"""Model mapping checks that do not need a running database."""

from sqlalchemy.orm import configure_mappers

import src.database.models  # noqa: F401
from src.database.base import Base


def test_models_map_to_expected_tables() -> None:
    configure_mappers()

    assert set(Base.metadata.tables) == {
        "clinical.patients",
        "clinical.encounters",
        "clinical.observations",
        "clinical.observation_codings",
        "clinical.conditions",
        "clinical.condition_codings",
        "clinical.users",
        "clinical.document_chunks",
        "clinical.consents",
        "clinical.clinical_items",
        "clinical.live_readings",
        "clinical.appointments",
        "clinical.appointment_log",
        "clinical.app_settings",
        "clinical.doctor_shifts",
        "clinical.lab_reports",
    }
