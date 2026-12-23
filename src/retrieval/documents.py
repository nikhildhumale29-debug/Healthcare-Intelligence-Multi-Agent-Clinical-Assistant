"""Turn structured records into short texts that can be searched."""

from collections import defaultdict

from src.database.models import Condition, Encounter, Observation

LINES_PER_CHUNK = 20
MAX_CHARS = 2000


def _day(value) -> str:
    return value.date().isoformat() if value else "unknown date"


def condition_text(condition: Condition) -> str:
    return (
        f"Condition: {condition.display_name or condition.code}. "
        f"Status: {condition.clinical_status or 'unknown'}. "
        f"Started: {_day(condition.onset_time)}."
    )


def _observation_line(item: Observation) -> str:
    value = item.value_text
    if item.value_numeric is not None:
        value = f"{float(item.value_numeric):g} {item.unit or ''}".strip()
    return f"- {item.display_name or item.code}: {value or 'no value'}"


def build_documents(
    conditions: list[Condition],
    encounters: list[Encounter],
    observations: list[Observation],
) -> list[tuple[str, int, str]]:
    """Return (source_type, source_id, text) for one patient's records."""
    documents = [("condition", c.id, condition_text(c)) for c in conditions]

    by_encounter: dict[int | None, list[Observation]] = defaultdict(list)
    for item in observations:
        by_encounter[item.encounter_id].append(item)

    for encounter in encounters:
        lines = [_observation_line(o) for o in by_encounter.get(encounter.id, [])]
        header = f"Visit on {_day(encounter.start_time)}."
        for start in range(0, max(len(lines), 1), LINES_PER_CHUNK):
            body = "\n".join(lines[start:start + LINES_PER_CHUNK])
            text = f"{header}\n{body}".strip()[:MAX_CHARS]
            documents.append(("encounter", encounter.id, text))
    return documents
