"""Agent routing tests. No database or AI model is needed."""

from src.agents import graph
from src.database.models import DocumentChunk, Observation


def test_routes_questions_to_the_right_agent() -> None:
    cases = {
        "What conditions does this patient have?": "conditions",
        "What was the last body weight?": "latest",
        "Has the patient had a flu shot?": "records",
        "What medicine should I take?": "safety",
        "I have chest pain": "safety",
    }

    for question, expected in cases.items():
        assert graph.route({"question": question}) == expected, question


def test_latest_picks_the_best_matching_test() -> None:
    rows = [
        Observation(display_name="Body Height"),
        Observation(display_name="Body Weight"),
    ]

    matched = graph.match_latest(rows, "What was the last body weight?")

    assert [r.display_name for r in matched] == ["Body Weight"]


def test_emergency_reply_needs_no_model(monkeypatch) -> None:
    def fail(*args):
        raise AssertionError("must not be called")

    monkeypatch.setattr(graph, "search", fail)
    monkeypatch.setattr(graph, "answer", fail)

    result = graph.run_assistant(None, 1, "I can’t breathe")

    assert result["agent"] == "safety"
    assert "112" in result["answer"]


def test_conditions_agent_passes_every_condition(monkeypatch) -> None:
    rows = [
        DocumentChunk(source_type="condition", source_id=n, content=f"C{n}")
        for n in range(10)
    ]
    monkeypatch.setattr(graph, "all_conditions", lambda db, patient_id: rows)
    monkeypatch.setattr(graph, "answer", lambda q, sources: f"{len(sources)} found")

    result = graph.run_assistant(None, 1, "List all conditions")

    assert result["answer"] == "10 found"
