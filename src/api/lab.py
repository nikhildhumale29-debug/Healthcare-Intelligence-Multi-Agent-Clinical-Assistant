"""Test reports: pathology staff add them; patients and doctors read them."""

from datetime import date
from typing import Annotated

from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    HTTPException,
    Response,
    UploadFile,
)
from sqlalchemy import select

from src.api.admin import Db
from src.database.models import LabReport, Patient, User
from src.healthcare.shifts import today
from src.security import audit
from src.security.access import CurrentUser, require_patient_access

MAX_PDF = 5 * 1024 * 1024
router = APIRouter(tags=["lab reports"])


def require_pathology(user: CurrentUser) -> User:
    if user.role != "pathology":
        audit.record("lab_access", allowed=False, user_id=user.id)
        raise HTTPException(status_code=403, detail="Not allowed")
    return user


Lab = Annotated[User, Depends(require_pathology)]


def _out(report: LabReport) -> dict:
    return {
        "id": report.id,
        "patient_id": report.patient_id,
        "test_name": report.test_name,
        "result": report.result,
        "report_date": report.report_date,
        "has_pdf": report.pdf_size is not None,
    }


def _download(report: LabReport | None) -> Response:
    if report is None or report.pdf is None:
        raise HTTPException(status_code=404, detail="No PDF for this report")
    # A fixed name and "attachment" stop the browser opening it as a page.
    return Response(
        report.pdf,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="report-{report.id}.pdf"',
            "X-Content-Type-Options": "nosniff",
            "Cache-Control": "no-store",
        },
    )


@router.get("/lab/patients/{patient_id}")
def find_patient(patient_id: int, user: Lab, db: Db) -> dict:
    """Only enough to check that the report goes to the right person."""
    patient = db.get(Patient, patient_id)
    if patient is None:
        raise HTTPException(status_code=404, detail="Patient not found")
    audit.record(
        "lab_patient_check", allowed=True, user_id=user.id, patient_id=patient_id
    )
    return {
        "id": patient.id,
        "name": patient.display_name,
        "gender": patient.gender,
        "birth_date": patient.birth_date,
    }


@router.post("/lab/reports", status_code=201)
def add_report(
    user: Lab,
    db: Db,
    patient_id: Annotated[int, Form(gt=0, le=2_147_483_647)],
    test_name: Annotated[str, Form(min_length=2, max_length=160)],
    result: Annotated[str, Form(min_length=1, max_length=4000)],
    report_date: Annotated[date, Form()],
    pdf: Annotated[UploadFile | None, File()] = None,
) -> dict:
    if db.get(Patient, patient_id) is None:
        raise HTTPException(status_code=404, detail="Patient not found")
    if report_date > today():
        raise HTTPException(status_code=422, detail="Date cannot be in the future")

    content = None
    if pdf is not None:
        content = pdf.file.read(MAX_PDF + 1)
        if len(content) > MAX_PDF:
            raise HTTPException(status_code=413, detail="PDF is larger than 5 MB")
        if not content.startswith(b"%PDF-"):
            raise HTTPException(status_code=422, detail="The file is not a PDF")

    report = LabReport(
        patient_id=patient_id,
        uploaded_by=user.id,
        test_name=test_name.strip(),
        result=result.strip(),
        report_date=report_date,
        pdf=content,
        pdf_size=len(content) if content else None,
    )
    db.add(report)
    db.flush()
    audit.record(
        "lab_report_added", allowed=True, user_id=user.id, patient_id=patient_id
    )
    db.commit()
    return {"id": report.id}


@router.get("/lab/reports")
def my_uploads(user: Lab, db: Db) -> list[dict]:
    reports = db.scalars(
        select(LabReport)
        .where(LabReport.uploaded_by == user.id)
        .order_by(LabReport.id.desc())
        .limit(100)
    )
    return [_out(r) for r in reports]


@router.get(
    "/patients/{patient_id}/reports",
    dependencies=[Depends(require_patient_access)],
)
def patient_reports(patient_id: int, db: Db, limit: int = 20, offset: int = 0):
    limit, offset = max(1, min(limit, 100)), max(0, offset)
    reports = list(db.scalars(
        select(LabReport)
        .where(LabReport.patient_id == patient_id)
        .order_by(LabReport.report_date.desc(), LabReport.id.desc())
    ))
    return {
        "total": len(reports),
        "limit": limit,
        "offset": offset,
        "items": [_out(r) for r in reports[offset:offset + limit]],
    }


@router.get(
    "/patients/{patient_id}/reports/{report_id}/pdf",
    dependencies=[Depends(require_patient_access)],
)
def patient_pdf(patient_id: int, report_id: int, db: Db) -> Response:
    report = db.get(LabReport, report_id)
    # The report must belong to the patient whose access was checked.
    if report is not None and report.patient_id != patient_id:
        report = None
    return _download(report)
