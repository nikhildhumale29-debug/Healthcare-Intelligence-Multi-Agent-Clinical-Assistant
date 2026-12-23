"""Tests for medicines, allergies, procedures and immunizations."""

from src.agents import graph
from src.ingestion.fhir_items import build_items


def test_maps_allergy_for_its_patient_only() -> None:
    allergy = {
        "resourceType": "AllergyIntolerance",
        "id": "a1",
        "patient": {"reference": "urn:uuid:p1"},
        "code": {"text": "Peanut"},
        "clinicalStatus": {"coding": [{"code": "active"}]},
    }
    other = {**allergy, "id": "a2", "patient": {"reference": "urn:uuid:other"}}
    bundle = {"entry": [
        {"fullUrl": "urn:uuid:p1", "resource": {"resourceType": "Patient", "id": "p1"}},
        {"resource": allergy},
        {"resource": other},
    ]}

    patient_id, rows = build_items(bundle)

    assert patient_id == "p1"
    assert [(r["kind"], r["display_name"], r["status"]) for r in rows] == [
        ("allergy", "Peanut", "active")
    ]


def test_routes_and_answers_without_a_model(monkeypatch) -> None:
    monkeypatch.setattr(graph, "patient_items", lambda *args: [])

    result = graph.run_assistant(None, 1, "Any allergies?")

    assert result["agent"] == "items"
    assert "does not prove" in result["answer"]
    assert graph.route({"question": "What medicine should I take?"}) == "safety"


def test_patient_cannot_list_another_patients_medicines(
    make_client, two_patient_ids
) -> None:
    own, other = two_patient_ids
    client = make_client("patient", own)

    assert client.get(f"/api/v1/patients/{own}/items/medications").status_code == 200
    assert client.get(f"/api/v1/patients/{other}/items/medications").status_code == 403
