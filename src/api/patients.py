"""Read-only patient record endpoints."""

from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from src.api.schemas import (
    ConditionOut,
    EncounterOut,
    ItemOut,
    LiveOut,
    ObservationOut,
    Page,
    PatientOut,
)
from src.database.connection import get_db
from src.database.models import (
    ClinicalItem,
    Condition,
    Consent,
    Encounter,
    LiveReading,
    Observation,
    Patient,
)
from src.security.access import (
    CurrentUser,
    require_patient_access,
    require_professional,
)

router = APIRouter(prefix="/patients", tags=["patients"])

Db = Annotated[Session, Depends(get_db)]
Limit = Annotated[int, Query(ge=1, le=100)]
Offset = Annotated[int, Query(ge=0)]
OwnRecord = [Depends(require_patient_access)]


def _page(db: Session, query, order_by, limit: int, offset: int) -> dict:
    total = db.scalar(select(func.count()).select_from(query.subquery()))
    items = db.scalars(query.order_by(*order_by).limit(limit).offset(offset)).all()
    return {"total": total, "limit": limit, "offset": offset, "items": items}


def _patient_or_404(db: Session, patient_id: int) -> Patient:
    patient = db.get(Patient, patient_id)
    if patient is None:
        raise HTTPException(status_code=404, detail="Patient not found")
    return patient


@router.get(
    "",
    response_model=Page[PatientOut],
    dependencies=[Depends(require_professional)],
)
def list_patients(
    db: Db, user: CurrentUser, limit: Limit = 20, offset: Offset = 0
):
    # Leave out patients who have withdrawn consent.
    blocked = select(Consent.patient_id).where(Consent.sharing_allowed.is_(False))
    query = select(Patient)
    if user.role != "admin":  # an admin is here only in an emergency
        query = query.where(Patient.id.not_in(blocked))
    return _page(db, query, [Patient.id], limit, offset)


@router.get("/{patient_id}", response_model=PatientOut, dependencies=OwnRecord)
def get_patient(patient_id: int, db: Db):
    return _patient_or_404(db, patient_id)


@router.get(
    "/{patient_id}/encounters",
    response_model=Page[EncounterOut],
    dependencies=OwnRecord,
)
def list_encounters(patient_id: int, db: Db, limit: Limit = 20, offset: Offset = 0):
    _patient_or_404(db, patient_id)
    query = select(Encounter).where(Encounter.patient_id == patient_id)
    order = [Encounter.start_time.desc().nulls_last(), Encounter.id]
    return _page(db, query, order, limit, offset)


@router.get(
    "/{patient_id}/observations",
    response_model=Page[ObservationOut],
    dependencies=OwnRecord,
)
def list_observations(
    patient_id: int,
    db: Db,
    code: str | None = None,
    limit: Limit = 20,
    offset: Offset = 0,
):
    _patient_or_404(db, patient_id)
    query = select(Observation).where(Observation.patient_id == patient_id)
    if code:
        query = query.where(Observation.code == code)
    order = [Observation.effective_time.desc().nulls_last(), Observation.id]
    return _page(db, query, order, limit, offset)


@router.get(
    "/{patient_id}/live",
    response_model=Page[LiveOut],
    dependencies=OwnRecord,
)
def list_live(patient_id: int, db: Db, limit: Limit = 20, offset: Offset = 0):
    _patient_or_404(db, patient_id)
    query = select(LiveReading).where(LiveReading.patient_id == patient_id)
    order = [LiveReading.recorded_at.desc(), LiveReading.id.desc()]
    return _page(db, query, order, limit, offset)


KINDS = {
    "medications": "medication",
    "allergies": "allergy",
    "procedures": "procedure",
    "immunizations": "immunization",
}


@router.get(
    "/{patient_id}/items/{group}",
    response_model=Page[ItemOut],
    dependencies=OwnRecord,
)
def list_items(
    patient_id: int,
    group: Literal["medications", "allergies", "procedures", "immunizations"],
    db: Db,
    limit: Limit = 20,
    offset: Offset = 0,
):
    _patient_or_404(db, patient_id)
    query = select(ClinicalItem).where(
        ClinicalItem.patient_id == patient_id,
        ClinicalItem.kind == KINDS[group],
    )
    order = [ClinicalItem.event_time.desc().nulls_last(), ClinicalItem.id]
    return _page(db, query, order, limit, offset)


@router.get(
    "/{patient_id}/conditions",
    response_model=Page[ConditionOut],
    dependencies=OwnRecord,
)
def list_conditions(patient_id: int, db: Db, limit: Limit = 20, offset: Offset = 0):
    _patient_or_404(db, patient_id)
    query = select(Condition).where(Condition.patient_id == patient_id)
    order = [Condition.onset_time.desc().nulls_last(), Condition.id]
    return _page(db, query, order, limit, offset)
