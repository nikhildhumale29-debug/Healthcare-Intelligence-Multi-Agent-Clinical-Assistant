"""Self-RAG tests. The database and Gemini are replaced by fakes."""

from src.database.models import DocumentChunk
from src.retrieval import self_rag as sr


def _chunk(n: int, text: str) -> DocumentChunk:
    return DocumentChunk(source_type="observation", source_id=n, content=text)


def test_irrelevant_sources_are_dropped(monkeypatch) -> None:
    chunks = [_chunk(1, "Flu shot given 2019"), _chunk(2, "Body weight 72 kg")]
    monkeypatch.setattr(sr, "search", lambda db, pid, q: chunks)

    def fake_chat(system, user):
        if '"relevant"' in user:
            return '{"relevant": [1]}'
        if '"supported"' in user:
            return '{"supported": true, "useful": true, "better_query": ""}'
        return "A flu shot was given in 2019 [1]."

    monkeypatch.setattr(sr, "chat", fake_chat)

    text, kept = sr.self_rag(None, 1, "Has the patient had a flu shot?")

    assert kept == [chunks[0]]
    assert "2019" in text


def test_unsupported_answer_becomes_no_answer(monkeypatch) -> None:
    chunks = [_chunk(1, "Body weight 72 kg")]
    monkeypatch.setattr(sr, "search", lambda db, pid, q: chunks)

    def fake_chat(system, user):
        if '"relevant"' in user:
            return '{"relevant": [1]}'
        if '"supported"' in user:
            return '{"supported": false, "useful": true, "better_query": ""}'
        return "The patient had a flu shot."

    monkeypatch.setattr(sr, "chat", fake_chat)

    text, kept = sr.self_rag(None, 1, "Has the patient had a flu shot?")

    assert text == sr.NO_ANSWER
    assert kept == []


def test_unreadable_grading_gives_no_answer(monkeypatch) -> None:
    monkeypatch.setattr(sr, "search", lambda db, pid, q: [_chunk(1, "Asthma")])
    monkeypatch.setattr(sr, "chat", lambda system, user: "not json")

    text, kept = sr.self_rag(None, 1, "Any allergies?")

    assert text == sr.NO_ANSWER
    assert kept == []
