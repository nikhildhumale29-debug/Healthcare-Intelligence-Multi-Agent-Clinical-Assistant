"""Load medicines, allergies, procedures and immunizations.

Run after the patients are loaded. Safe to run again: stored rows are skipped.
"""

import json
import zipfile
from collections import Counter
from typing import Any

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert

from src.database.models import ClinicalItem, Patient
from src.ingestion.fhir_loader import (
    DEFAULT_SOURCE,
    _cut,
    _datetime,
    _first_code,
    _label,
)

# FHIR resource type -> (kind, field that names the thing)
TYPES = {
    "MedicationRequest": ("medication", "medicationCodeableConcept"),
    "AllergyIntolerance": ("allergy", "code"),
    "Procedure": ("procedure", "code"),
    "Immunization": ("immunization", "vaccineCode"),
}


def build_items(bundle: dict[str, Any]) -> tuple[str, list[dict[str, Any]]]:
    """Return the patient's FHIR id and the rows for one Bundle."""
    entries = bundle.get("entry", [])
    patient_url, patient = next(
        (e.get("fullUrl"), e["resource"])
        for e in entries
        if e.get("resource", {}).get("resourceType") == "Patient"
    )
    patient_keys = {patient_url, f"Patient/{patient['id']}"}
    # Some medicines are stored separately and only referenced.
    medications: dict[str, Any] = {}
    for entry in entries:
        resource = entry.get("resource", {})
        if resource.get("resourceType") == "Medication":
            medications[entry.get("fullUrl")] = resource.get("code")
            medications[f"Medication/{resource['id']}"] = resource.get("code")

    rows = []
    for entry in entries:
        resource = entry.get("resource", {})
        if resource.get("resourceType") not in TYPES:
            continue
        kind, name_field = TYPES[resource["resourceType"]]
        # Allergies and immunizations use "patient"; the others use "subject".
        owner = resource.get("subject") or resource.get("patient") or {}
        if owner.get("reference") not in patient_keys:
            continue
        concept = resource.get(name_field) or medications.get(
            resource.get("medicationReference", {}).get("reference")
        )
        status = resource.get("status")
        if kind == "allergy":
            status = _first_code(resource.get("clinicalStatus"))
        when = (
            resource.get("authoredOn")
            or resource.get("performedDateTime")
            or resource.get("performedPeriod", {}).get("start")
            or resource.get("occurrenceDateTime")
            or resource.get("recordedDate")
            or resource.get("onsetDateTime")
        )
        rows.append({
            "kind": kind,
            "fhir_resource_id": resource["id"],
            "code": _cut(_first_code(concept), 128),
            "display_name": _cut(_label(concept), 512),
            "status": _cut(status, 64),
            "event_time": _datetime(when),
        })
    return patient["id"], rows


def main() -> int:
    from src.database.connection import SessionLocal

    totals: Counter = Counter()
    with zipfile.ZipFile(DEFAULT_SOURCE) as archive:
        names = sorted(n for n in archive.namelist() if n.lower().endswith(".json"))
        for index, name in enumerate(names, start=1):
            fhir_id, rows = build_items(json.loads(archive.read(name)))
            with SessionLocal() as db, db.begin():
                patient_id = db.scalar(
                    select(Patient.id).where(Patient.fhir_resource_id == fhir_id)
                )
                if patient_id is None:
                    totals["patients_not_loaded"] += 1
                    continue
                if rows:
                    for row in rows:
                        row["patient_id"] = patient_id
                    db.execute(
                        insert(ClinicalItem)
                        .values(rows)
                        .on_conflict_do_nothing(index_elements=["fhir_resource_id"])
                    )
            totals.update(row["kind"] for row in rows)
            if index % 100 == 0:
                print(f"Processed {index}/{len(names)} Bundles")
    print(dict(totals))
    return 0
