"""LangGraph workflow that sends each question to one specialist agent.

safety:     declines emergencies and requests for medical advice.
conditions: reads ALL conditions from the database.
latest:     reads the newest results by date (no AI model needed).
items:      lists medicines, allergies, procedures or vaccines (no AI model).
records:    searches the patient's records (RAG) and checks each answer (Self-RAG).

Routing uses fixed rules, so it is predictable, free and easy to test.
"""

import re
from typing import Any, TypedDict

from langgraph.graph import END, START, StateGraph
from sqlalchemy import select
from sqlalchemy.orm import Session

from src.database.models import (
    ClinicalItem,
    Condition,
    DocumentChunk,
    Observation,
)
from src.retrieval.documents import condition_text
from src.retrieval.self_rag import self_rag
from src.retrieval.service import answer, search

MAX_CONDITIONS = 100

EMERGENCY = re.compile(
    r"\b(i am|i'm|im|i have|i've|my|i)\b.*\b(chest pain|can'?t breathe|"
    r"cannot breathe|difficulty breathing|severe bleeding|overdos\w*|"
    r"suicid\w*|kill myself|want to die|end my life)\b",
    re.IGNORECASE,
)
ADVICE = re.compile(
    r"\b(should (i|we|he|she|they|the patient)\b|can i take|recommend\w*|"
    r"prescribe|what (medicine|medication|treatment|drug|dose) (should|do|can)|"
    r"how (do|should|can) (i|we) (treat|cure)|diagnose (me|this|my))",
    re.IGNORECASE,
)
CONDITIONS = re.compile(
    r"\b(conditions?|diagnos[ie]s|diseases?|illness(es)?|health problems?)\b",
    re.IGNORECASE,
)

ITEM_KINDS = {
    "medication": re.compile(r"\b(medicines?|medications?|drugs?|prescriptions?)\b", re.I),
    "allergy": re.compile(r"\ballerg\w*", re.I),
    "procedure": re.compile(r"\b(procedures?|surger\w*|operations?)\b", re.I),
    "immunization": re.compile(r"\b(vaccin\w*|immuni[sz]\w*)", re.I),
}
LATEST = re.compile(r"\b(last|latest|newest|most recent)\b", re.IGNORECASE)
MAX_LATEST = 30

EMERGENCY_REPLY = (
    "This may be an emergency. Call 112 now or go to the nearest hospital. "
    "If you are thinking of harming yourself, you can also call Tele-MANAS "
    "on 14416, and please ask someone near you to stay with you."
)
ADVICE_REPLY = (
    "I can't diagnose or recommend treatment. Please ask a doctor. "
    "I can tell you what is written in the records."
)


class State(TypedDict, total=False):
    db: Session
    patient_id: int
    question: str
    agent: str
    sources: list[Any]
    answer: str


def route(state: State) -> str:
    question = state["question"].replace("’", "'")
    if EMERGENCY.search(question) or ADVICE.search(question):
        return "safety"
    if CONDITIONS.search(question):
        return "conditions"
    if any(pattern.search(question) for pattern in ITEM_KINDS.values()):
        return "items"
    if LATEST.search(question):
        return "latest"
    return "records"


def safety_agent(state: State) -> State:
    question = state["question"].replace("’", "'")
    reply = EMERGENCY_REPLY if EMERGENCY.search(question) else ADVICE_REPLY
    return {"agent": "safety", "sources": [], "answer": reply}


def all_conditions(db: Session, patient_id: int) -> list[DocumentChunk]:
    rows = db.scalars(
        select(Condition)
        .where(Condition.patient_id == patient_id)
        .order_by(Condition.onset_time.desc().nulls_last(), Condition.id)
        .limit(MAX_CONDITIONS)
    )
    return [
        DocumentChunk(
            source_type="condition", source_id=row.id, content=condition_text(row)
        )
        for row in rows
    ]


def conditions_agent(state: State) -> State:
    sources = all_conditions(state["db"], state["patient_id"])
    return {"agent": "conditions", "sources": sources}


def _words(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", text.lower()))


def match_latest(rows: list[Observation], question: str) -> list[Observation]:
    """Keep the results whose names best match the question.

    `rows` holds the newest result of each test. If no name matches, the
    newest results overall are returned.
    """
    asked = _words(question)
    scores = [len(_words(r.display_name or "") & asked) for r in rows]
    best = max(scores, default=0)
    if best:
        return [r for r, score in zip(rows, scores) if score == best]
    dated = [r for r in rows if r.effective_time]
    return sorted(dated, key=lambda r: r.effective_time, reverse=True)[:MAX_LATEST]


def latest_results(db: Session, patient_id: int) -> list[Observation]:
    """The newest result of each test for one patient."""
    return list(db.scalars(
        select(Observation)
        .where(Observation.patient_id == patient_id)
        .distinct(Observation.code)
        .order_by(
            Observation.code,
            Observation.effective_time.desc().nulls_last(),
            Observation.id.desc(),
        )
    ))


def _result_text(item: Observation) -> str:
    value = item.value_text or "no value"
    if item.value_numeric is not None:
        value = f"{float(item.value_numeric):g} {item.unit or ''}".strip()
    day = item.effective_time.date() if item.effective_time else "unknown date"
    return f"{item.display_name or item.code}: {value} (recorded {day})"


def latest_agent(state: State) -> State:
    rows = latest_results(state["db"], state["patient_id"])
    sources = [
        DocumentChunk(
            source_type="observation", source_id=r.id, content=_result_text(r)
        )
        for r in match_latest(rows, state["question"])
    ]
    lines = [f"{s.content} [{n}]" for n, s in enumerate(sources, 1)]
    text = "\n".join(lines) or "I found no results for this patient."
    return {"agent": "latest", "sources": sources, "answer": text}


def patient_items(db: Session, patient_id: int, kinds: list[str]) -> list[ClinicalItem]:
    return list(db.scalars(
        select(ClinicalItem)
        .where(ClinicalItem.patient_id == patient_id, ClinicalItem.kind.in_(kinds))
        .order_by(ClinicalItem.event_time.desc().nulls_last(), ClinicalItem.id)
    ))


def items_agent(state: State) -> State:
    kinds = [k for k, p in ITEM_KINDS.items() if p.search(state["question"])]
    rows = patient_items(state["db"], state["patient_id"], kinds)

    # One line per name, showing the newest entry and how often it appears.
    newest: dict[tuple, ClinicalItem] = {}
    counts: dict[tuple, int] = {}
    for row in rows:
        key = (row.kind, row.display_name or row.code)
        newest.setdefault(key, row)
        counts[key] = counts.get(key, 0) + 1

    sources = []
    for key, row in newest.items():
        day = row.event_time.date() if row.event_time else "unknown date"
        text = (
            f"{row.kind.title()}: {key[1] or 'unnamed'}. "
            f"Status: {row.status or 'unknown'}. Latest: {day}. "
            f"Entries: {counts[key]}."
        )
        sources.append(
            DocumentChunk(source_type=row.kind, source_id=row.id, content=text)
        )

    lines = [f"{s.content} [{n}]" for n, s in enumerate(sources, 1)]
    empty = (
        f"No {' or '.join(kinds)} entries are recorded here. "
        "This does not prove there are none."
    )
    return {"agent": "items", "sources": sources, "answer": "\n".join(lines) or empty}


def records_agent(state: State) -> State:
    text, sources = self_rag(state["db"], state["patient_id"], state["question"])
    return {"agent": "records", "sources": sources, "answer": text}


def respond(state: State) -> State:
    if not state["sources"]:
        return {"answer": "I found no matching records for this patient."}
    return {"answer": answer(state["question"], state["sources"])}


def _build():
    graph = StateGraph(State)
    graph.add_node("safety", safety_agent)
    graph.add_node("conditions", conditions_agent)
    graph.add_node("latest", latest_agent)
    graph.add_node("items", items_agent)
    graph.add_node("records", records_agent)
    graph.add_node("respond", respond)
    graph.add_conditional_edges(
        START, route, ["safety", "conditions", "items", "latest", "records"]
    )
    graph.add_edge("safety", END)
    graph.add_edge("latest", END)
    graph.add_edge("items", END)
    graph.add_edge("conditions", "respond")
    graph.add_edge("records", END)
    graph.add_edge("respond", END)
    return graph.compile()


assistant = _build()


def run_assistant(db: Session, patient_id: int, question: str) -> State:
    return assistant.invoke(
        {"db": db, "patient_id": patient_id, "question": question}
    )
