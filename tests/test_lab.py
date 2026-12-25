"""Pathology report tests."""

from sqlalchemy import delete

from src.database.connection import SessionLocal
from src.database.models import LabReport
from src.healthcare.shifts import today

PDF = b"%PDF-1.4\n% test file\n"


def _form(patient_id: int) -> dict:
    return {
        "patient_id": str(patient_id),
        "test_name": "Blood sugar",
        "result": "Sample result",
        "report_date": today().isoformat(),
    }


def test_report_and_pdf_reach_only_the_right_people(
    make_client, two_patient_ids
) -> None:
    own, other = two_patient_ids[1], two_patient_ids[0]
    lab = make_client("pathology")
    patient = make_client("patient", own)
    stranger = make_client("patient", other)

    try:
        files = {"pdf": ("x.pdf", PDF, "application/pdf")}
        created = lab.post("/api/v1/lab/reports", data=_form(own), files=files)
        assert created.status_code == 201
        url = f"/api/v1/patients/{own}/reports/{created.json()['id']}/pdf"

        assert patient.get(url).content == PDF
        assert stranger.get(url).status_code == 403
        assert lab.get(f"/api/v1/patients/{own}").status_code == 403
        assert patient.post(
            "/api/v1/lab/reports", data=_form(own)
        ).status_code == 403
    finally:
        with SessionLocal() as db, db.begin():
            db.execute(delete(LabReport).where(LabReport.patient_id == own,
                                               LabReport.test_name == "Blood sugar",
                                               LabReport.result == "Sample result"))


def test_a_file_that_is_not_a_pdf_is_refused(
    make_client, two_patient_ids
) -> None:
    lab = make_client("pathology")
    files = {"pdf": ("x.pdf", b"<html></html>", "application/pdf")}

    response = lab.post(
        "/api/v1/lab/reports", data=_form(two_patient_ids[1]), files=files
    )

    assert response.status_code == 422
