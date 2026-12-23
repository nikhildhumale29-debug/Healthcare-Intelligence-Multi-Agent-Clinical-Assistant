"""Load Synthea FHIR R4 Bundles into the clinical PostgreSQL tables.

Each Bundle (one patient) is saved in its own transaction. Patients that are
already stored are skipped, so an interrupted load can simply be run again.
"""
from __future__ import annotations

import argparse
import json
import logging
import zipfile
from collections import Counter
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path, PurePosixPath
from typing import Any

from sqlalchemy import select

from src.database.models import (
    Condition,
    ConditionCoding,
    Encounter,
    Observation,
    ObservationCoding,
    Patient,
)

LOGGER = logging.getLogger("fhir_loader")
DEFAULT_SOURCE = Path("data/raw/synthea_sample_data_fhir_r4_sep2019.zip")


def _cut(value: Any, length: int) -> str | None:
    """Return text that fits the column, or None."""
    if not isinstance(value, str) or not value:
        return None
    return value[:length]


def _datetime(value: Any) -> datetime | None:
    """Parse a full FHIR dateTime. Partial dates such as '2019' give None."""
    if not isinstance(value, str) or len(value) < 10:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def _date(value: Any) -> date | None:
    if not isinstance(value, str):
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        return None


def _codings(concept: Any) -> list[dict[str, Any]]:
    if not isinstance(concept, dict):
        return []
    return [c for c in concept.get("coding", []) if c.get("code")]


def _first_code(concept: Any) -> str | None:
    codings = _codings(concept)
    return codings[0]["code"] if codings else None


def _label(concept: Any) -> str | None:
    """Human-readable name of a CodeableConcept."""
    if not isinstance(concept, dict):
        return None
    if concept.get("text"):
        return concept["text"]
    return next((c["display"] for c in _codings(concept) if c.get("display")), None)


def _coding_rows(model: type, concept: Any) -> list[Any]:
    return [
        model(
            system=_cut(coding.get("system"), 512),
            code=coding["code"][:128],
            display=_cut(coding.get("display"), 512),
            version=_cut(coding.get("version"), 128),
            user_selected=coding.get("userSelected"),
            sequence=position,
        )
        for position, coding in enumerate(_codings(concept))
    ]


def _value(item: dict[str, Any]) -> tuple[Decimal | None, str | None, str | None]:
    """Return (number, text, unit) for an Observation or one of its components."""
    quantity = item.get("valueQuantity")
    if isinstance(quantity, dict) and quantity.get("value") is not None:
        return Decimal(str(quantity["value"])), None, _cut(quantity.get("unit"), 64)
    if "valueString" in item:
        return None, item["valueString"], None
    if "valueCodeableConcept" in item:
        return None, _label(item["valueCodeableConcept"]), None
    if "valueBoolean" in item:
        return None, str(item["valueBoolean"]).lower(), None
    return None, None, None


def _component_text(resource: dict[str, Any]) -> str | None:
    """Readable text for multi-part results such as blood pressure."""
    parts = []
    for component in resource.get("component", []):
        number, text, unit = _value(component)
        shown = number if number is not None else text
        if shown is not None:
            name = _label(component.get("code")) or "value"
            parts.append(f"{name}: {shown} {unit or ''}".strip())
    return "; ".join(parts) or None


def build_patient_record(
    bundle: dict[str, Any], bundle_id: str
) -> tuple[Patient, Counter]:
    """Turn one Bundle into a Patient object with its related records."""
    entries = [e for e in bundle.get("entry", []) if isinstance(e.get("resource"), dict)]

    def of_type(resource_type: str):
        for entry in entries:
            if entry["resource"].get("resourceType") == resource_type:
                yield entry.get("fullUrl"), entry["resource"]

    def reference_keys(full_url: str | None, resource: dict[str, Any]) -> list[str]:
        keys = [f"{resource['resourceType']}/{resource['id']}"]
        if full_url:
            keys.append(full_url)
        return keys

    def common(full_url: str | None, resource: dict[str, Any]) -> dict[str, Any]:
        return {
            "fhir_resource_id": resource["id"],
            "source_bundle_id": bundle_id[:128],
            "source_full_url": full_url,
        }

    patients = list(of_type("Patient"))
    if len(patients) != 1:
        raise ValueError(f"Expected 1 Patient in Bundle, found {len(patients)}")
    patient_url, source = patients[0]

    # Keep only the medical record number; never SSN, passport or licence.
    record_number = next(
        (
            identifier.get("value")
            for identifier in source.get("identifier", [])
            if _first_code(identifier.get("type")) == "MR"
        ),
        None,
    )
    patient = Patient(
        **common(patient_url, source),
        identifier=_cut(record_number, 255),
        gender=_cut(source.get("gender"), 32),
        birth_date=_date(source.get("birthDate")),
        active=source.get("active", True),
    )
    patient_keys = set(reference_keys(patient_url, source))
    counts: Counter = Counter(patients=1)

    def belongs_to_patient(resource: dict[str, Any]) -> bool:
        if resource.get("subject", {}).get("reference") in patient_keys:
            return True
        counts["skipped_no_patient"] += 1
        return False

    encounters: dict[str, Encounter] = {}
    for full_url, item in of_type("Encounter"):
        if not belongs_to_patient(item):
            continue
        period = item.get("period", {})
        encounter = Encounter(
            **common(full_url, item),
            patient=patient,
            status=_cut(item.get("status"), 32) or "unknown",
            encounter_class=_cut(item.get("class", {}).get("code"), 64),
            start_time=_datetime(period.get("start")),
            end_time=_datetime(period.get("end")),
        )
        for key in reference_keys(full_url, item):
            encounters[key] = encounter
        counts["encounters"] += 1

    def encounter_of(resource: dict[str, Any]) -> Encounter | None:
        return encounters.get(resource.get("encounter", {}).get("reference"))

    for full_url, item in of_type("Observation"):
        if not belongs_to_patient(item):
            continue
        concept = item.get("code")
        number, text, unit = _value(item)
        if number is None and text is None:
            text = _component_text(item)
        Observation(
            **common(full_url, item),
            patient=patient,
            encounter=encounter_of(item),
            code=_cut(_first_code(concept), 128) or "unknown",
            display_name=_cut(_label(concept), 255),
            value_numeric=number,
            value_text=text,
            unit=unit,
            status=_cut(item.get("status"), 32) or "unknown",
            effective_time=_datetime(
                item.get("effectiveDateTime")
                or item.get("effectivePeriod", {}).get("start")
            ),
            codings=_coding_rows(ObservationCoding, concept),
        )
        counts["observations"] += 1

    for full_url, item in of_type("Condition"):
        if not belongs_to_patient(item):
            continue
        concept = item.get("code")
        notes = "\n".join(n["text"] for n in item.get("note", []) if n.get("text"))
        Condition(
            **common(full_url, item),
            patient=patient,
            encounter=encounter_of(item),
            code=_cut(_first_code(concept), 128) or "unknown",
            display_name=_cut(_label(concept), 255),
            clinical_status=_cut(_first_code(item.get("clinicalStatus")), 64),
            verification_status=_cut(_first_code(item.get("verificationStatus")), 64),
            severity=_cut(_label(item.get("severity")), 64),
            category=_cut(_first_code(next(iter(item.get("category", [])), None)), 128),
            body_site=_cut(_label(next(iter(item.get("bodySite", [])), None)), 255),
            note=notes or None,
            onset_time=_datetime(item.get("onsetDateTime")),
            recorded_date=_datetime(item.get("recordedDate")),
            codings=_coding_rows(ConditionCoding, concept),
        )
        counts["conditions"] += 1

    return patient, counts


def load_archive(source: Path, session_factory, limit: int | None = None) -> Counter:
    """Load Bundles from the ZIP. Returns totals, including failures."""
    totals: Counter = Counter()
    with zipfile.ZipFile(source) as archive:
        names = sorted(n for n in archive.namelist() if n.lower().endswith(".json"))
        if limit is not None:
            names = names[:limit]

        for index, name in enumerate(names, start=1):
            try:
                bundle = json.loads(archive.read(name).decode("utf-8"))
                patient, counts = build_patient_record(bundle, PurePosixPath(name).name)
                with session_factory() as session, session.begin():
                    exists = session.scalar(
                        select(Patient.id).where(
                            Patient.fhir_resource_id == patient.fhir_resource_id
                        )
                    )
                    if exists is None:
                        session.add(patient)
                    else:
                        counts = Counter(already_loaded=1)
                totals.update(counts)
            except Exception as exc:  # keep going; report at the end
                totals["failed_bundles"] += 1
                # Log the error type only, so patient data stays out of logs.
                LOGGER.error("Bundle %d failed: %s", index, type(exc).__name__)
                if totals["failed_bundles"] >= 5:
                    raise RuntimeError("Stopping after 5 failed Bundles") from exc

            if index % 50 == 0:
                LOGGER.info("Processed %d/%d Bundles", index, len(names))
    return totals


def main() -> int:
    parser = argparse.ArgumentParser(description="Load FHIR data into PostgreSQL.")
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    parser.add_argument("--limit", type=int, help="Load only the first N Bundles.")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")

    # Imported here so that tests do not need database settings.
    from src.database.connection import SessionLocal

    totals = load_archive(args.source, SessionLocal, args.limit)
    print(dict(totals))
    return 1 if totals["failed_bundles"] else 0
