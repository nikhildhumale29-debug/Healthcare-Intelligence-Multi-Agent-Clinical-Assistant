"""Mapping tests for the FHIR loader. No database is needed."""

from decimal import Decimal

import pytest

from src.ingestion.fhir_loader import build_patient_record


def _entry(resource: dict) -> dict:
    return {"fullUrl": f"urn:uuid:{resource['id']}", "resource": resource}


def _bundle() -> dict:
    subject = {"reference": "urn:uuid:p1"}
    patient = {
        "resourceType": "Patient",
        "id": "p1",
        "birthDate": "1980-05-01",
        "identifier": [
            {"type": {"coding": [{"code": "SS"}]}, "value": "do-not-store"},
            {"type": {"coding": [{"code": "MR"}]}, "value": "mrn-1"},
        ],
    }
    encounter = {
        "resourceType": "Encounter",
        "id": "e1",
        "status": "finished",
        "subject": subject,
        "class": {"code": "AMB"},
        "period": {"start": "2019-01-01T10:00:00+05:30"},
    }
    observation = {
        "resourceType": "Observation",
        "id": "o1",
        "status": "final",
        "subject": subject,
        "encounter": {"reference": "urn:uuid:e1"},
        "code": {"coding": [{"system": "http://loinc.org", "code": "29463-7"}]},
        "valueQuantity": {"value": 72.5, "unit": "kg"},
    }
    return {"resourceType": "Bundle", "entry": [
        _entry(patient), _entry(encounter), _entry(observation),
    ]}


def test_links_observation_to_patient_and_encounter() -> None:
    patient, counts = build_patient_record(_bundle(), "test.json")

    observation = patient.observations[0]
    assert observation.encounter is patient.encounters[0]
    assert observation.value_numeric == Decimal("72.5")
    assert observation.codings[0].code == "29463-7"
    assert counts["observations"] == 1


def test_stores_record_number_only() -> None:
    patient, _ = build_patient_record(_bundle(), "test.json")

    assert patient.identifier == "mrn-1"


def test_rejects_bundle_without_patient() -> None:
    with pytest.raises(ValueError, match="Expected 1 Patient"):
        build_patient_record({"entry": []}, "empty.json")
