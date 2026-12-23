"""RAG tests. The AI model is replaced by fakes."""

from datetime import datetime

from src.database.models import DocumentChunk, Encounter, Observation
from src.retrieval.documents import build_documents


def test_visit_text_contains_results() -> None:
    encounter = Encounter(id=7, start_time=datetime(2019, 3, 1))
    observation = Observation(
        encounter_id=7, code="29463-7", display_name="Body Weight",
        value_numeric=72.5, unit="kg",
    )

    documents = build_documents([], [encounter], [observation])

    assert documents == [
        ("encounter", 7, "Visit on 2019-03-01.\n- Body Weight: 72.5 kg")
    ]


def test_ask_is_limited_to_own_record(
    make_client, two_patient_ids, monkeypatch
) -> None:
    own, other = two_patient_ids
    chunk = DocumentChunk(source_type="condition", source_id=1, content="Asthma")
    result = {"agent": "conditions", "answer": "Asthma [1]", "sources": [chunk]}
    monkeypatch.setattr("src.api.ask.run_assistant", lambda *args: result)
    client = make_client("patient", own)
    body = {"question": "What conditions are recorded?"}

    allowed = client.post(f"/api/v1/patients/{own}/ask", json=body)
    denied = client.post(f"/api/v1/patients/{other}/ask", json=body)

    assert allowed.json()["sources"][0]["content"] == "Asthma"
    assert denied.status_code == 403
