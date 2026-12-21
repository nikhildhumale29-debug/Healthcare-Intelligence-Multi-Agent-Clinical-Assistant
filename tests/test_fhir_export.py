
import json
import zipfile
from pathlib import Path

import pyarrow.parquet as pq
import pytest

from src.ingestion.fhir_export import (
    _safe_archive_relative_path,
    export_fhir_archive,
)


def _write_test_zip(path: Path) -> None:
    patient = {
        "resourceType": "Patient",
        "id": "patient-1",
        "active": True,
        "name": [{"family": "Example"}],
    }
    observation = {
        "resourceType": "Observation",
        "id": "observation-1",
        "status": "final",
        "subject": {"reference": "Patient/patient-1"},
        "valueQuantity": {"value": 72, "unit": "kg"},
    }
    bundle = {
        "resourceType": "Bundle",
        "type": "transaction",
        "entry": [
            {"fullUrl": "urn:uuid:patient-1", "resource": patient},
            {"fullUrl": "urn:uuid:observation-1", "resource": observation},
        ],
    }
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr(
            "fhir/test-bundle.json",
            json.dumps(bundle, ensure_ascii=False).encode("utf-8"),
        )


def test_exports_json_ndjson_and_parquet(tmp_path: Path) -> None:
    source = tmp_path / "source.zip"
    output = tmp_path / "processed"
    _write_test_zip(source)

    report = export_fhir_archive(source, output)

    assert report.bundles_processed == 1
    assert report.resources_exported == 2
    assert report.resource_counts == {"Observation": 1, "Patient": 1}
    assert report.json_bundle_files == 1
    assert report.ndjson_files == 2
    assert report.parquet_files == 2

    preserved = output / "json" / "fhir" / "fhir" / "test-bundle.json"
    assert json.loads(preserved.read_text(encoding="utf-8"))["resourceType"] == "Bundle"

    patient_lines = (
        output / "ndjson" / "Patient.ndjson"
    ).read_text(encoding="utf-8").splitlines()
    assert len(patient_lines) == 1
    assert json.loads(patient_lines[0])["id"] == "patient-1"

    parquet_path = output / "parquet" / "Observation" / "part-00000.parquet"
    table = pq.read_table(parquet_path)
    assert table.num_rows == 1
    row = table.to_pylist()[0]
    assert row["resource_id"] == "observation-1"
    assert row["subject_reference"] == "Patient/patient-1"
    assert json.loads(row["resource_json"])["valueQuantity"]["value"] == 72

    saved_report = json.loads(
        (output / "fhir_export_report.json").read_text(encoding="utf-8")
    )
    assert saved_report["resources_exported"] == 2


def test_refuses_existing_output_without_overwrite(tmp_path: Path) -> None:
    source = tmp_path / "source.zip"
    output = tmp_path / "processed"
    _write_test_zip(source)
    output.mkdir()

    with pytest.raises(FileExistsError):
        export_fhir_archive(source, output)


def test_rejects_posix_zip_traversal(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="Unsafe ZIP member path"):
        _safe_archive_relative_path("../outside.json")


@pytest.mark.parametrize(
    "member_name",
    [
        r"..\outside.json",
        r"C:\outside.json",
        r"C:outside.json",
        r"\outside.json",
        "/outside.json",
    ],
)
def test_rejects_windows_or_absolute_zip_paths(member_name: str) -> None:
    with pytest.raises(ValueError, match="Unsafe ZIP member path"):
        _safe_archive_relative_path(member_name)


def test_rejects_duplicate_archive_paths(tmp_path: Path) -> None:
    source = tmp_path / "duplicate.zip"
    output = tmp_path / "processed"
    bundle = {
        "resourceType": "Bundle",
        "type": "transaction",
        "entry": [],
    }

    with zipfile.ZipFile(source, "w") as archive:
        archive.writestr("fhir/bundle.json", json.dumps(bundle))
        archive.writestr("fhir/bundle.json", json.dumps(bundle))

    report = export_fhir_archive(source, output)

    assert report.bundles_processed == 1
    assert report.duplicate_archive_paths == 1
    assert any("Duplicate ZIP member path" in item for item in report.errors)


def test_rejects_member_exceeding_uncompressed_size_limit(
    tmp_path: Path,
) -> None:
    source = tmp_path / "large-member.zip"
    output = tmp_path / "processed"
    _write_test_zip(source)

    with pytest.raises(ValueError, match="exceeds uncompressed size limit"):
        export_fhir_archive(
            source,
            output,
            max_member_bytes=10,
        )

    assert not output.exists()


def test_rejects_total_uncompressed_size_limit(tmp_path: Path) -> None:
    source = tmp_path / "total-limit.zip"
    output = tmp_path / "processed"

    with zipfile.ZipFile(source, "w") as archive:
        archive.writestr(
            "one.json",
            json.dumps({"resourceType": "Patient", "id": "1"}),
        )
        archive.writestr(
            "two.json",
            json.dumps({"resourceType": "Patient", "id": "2"}),
        )

    with pytest.raises(ValueError, match="Total uncompressed JSON size exceeds"):
        export_fhir_archive(
            source,
            output,
            max_total_bytes=20,
        )

    assert not output.exists()


def test_rejects_output_directory_that_contains_source(tmp_path: Path) -> None:
    project_dir = tmp_path / "project"
    project_dir.mkdir()
    source = project_dir / "source.zip"
    _write_test_zip(source)

    with pytest.raises(ValueError, match="must not overlap"):
        export_fhir_archive(source, project_dir, overwrite=True)


def test_rejects_output_path_inside_source_file(tmp_path: Path) -> None:
    source = tmp_path / "source.zip"
    _write_test_zip(source)
    output = source / "processed"

    with pytest.raises(ValueError, match="must not overlap"):
        export_fhir_archive(source, output)
