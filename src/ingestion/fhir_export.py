
"""Memory-efficient and defensive FHIR R4 Bundle exporter.

Exports original Bundle JSON, resource NDJSON, and resource Parquet.
The source ZIP is never modified. Output is staged before publication.
"""
from __future__ import annotations

import argparse
import json
import logging
import os
import re
import shutil
import tempfile
import time
import zipfile
from collections import Counter
from dataclasses import asdict, dataclass, field
from pathlib import Path, PurePosixPath, PureWindowsPath
from typing import Any

import pyarrow as pa
import pyarrow.parquet as pq

LOGGER = logging.getLogger("fhir_export")

MAX_JSON_MEMBERS = 10_000
MAX_MEMBER_BYTES = 256 * 1024 * 1024
MAX_TOTAL_JSON_BYTES = 8 * 1024 * 1024 * 1024
PARQUET_BATCH_SIZE = 1_000

PARQUET_SCHEMA = pa.schema([
    ("resource_type", pa.string()),
    ("resource_id", pa.string()),
    ("subject_reference", pa.string()),
    ("encounter_reference", pa.string()),
    ("resource_json", pa.string()),
])


@dataclass
class ExportReport:
    source_archive: str
    bundles_processed: int = 0
    resources_exported: int = 0
    resource_counts: dict[str, int] = field(default_factory=dict)
    json_bundle_files: int = 0
    ndjson_files: int = 0
    parquet_files: int = 0
    malformed_bundles: int = 0
    skipped_non_bundle_json: int = 0
    duplicate_archive_paths: int = 0
    errors: list[str] = field(default_factory=list)
    elapsed_seconds: float = 0.0
    output_directory: str = ""


def _safe_archive_relative_path(member_name: str) -> Path:
    """Reject POSIX and Windows absolute paths, traversal, and drive paths."""
    if not isinstance(member_name, str) or not member_name:
        raise ValueError("Empty or invalid ZIP member path")

    # ZIP paths conventionally use '/', but '\' is a separator on Windows.
    normalized = member_name.replace("\\", "/")
    posix_path = PurePosixPath(normalized)
    windows_path = PureWindowsPath(member_name)

    if (
        posix_path.is_absolute()
        or windows_path.is_absolute()
        or bool(windows_path.drive)
        or any(part in ("..", "") for part in normalized.split("/"))
        or "\x00" in member_name
    ):
        raise ValueError(f"Unsafe ZIP member path: {member_name}")

    if not posix_path.parts:
        raise ValueError(f"Empty ZIP member path: {member_name}")

    return Path(*posix_path.parts)


def _safe_resource_type(resource_type: str) -> str:
    """Create a safe output name from a resource type."""
    if not isinstance(resource_type, str) or not resource_type:
        raise ValueError("Resource type must be a non-empty string")

    safe = re.sub(r"[^A-Za-z0-9_-]", "_", resource_type)
    if safe in ("", ".", ".."):
        raise ValueError(f"Unsafe resource type: {resource_type!r}")
    return safe


def _reference(resource: dict[str, Any], key: str) -> str | None:
    value = resource.get(key)
    if isinstance(value, dict):
        ref = value.get("reference")
        return ref if isinstance(ref, str) else None
    return None


def _parquet_row(resource: dict[str, Any]) -> dict[str, str | None]:
    return {
        "resource_type": resource.get("resourceType")
        if isinstance(resource.get("resourceType"), str) else None,
        "resource_id": resource.get("id")
        if isinstance(resource.get("id"), str) else None,
        "subject_reference": _reference(resource, "subject"),
        "encounter_reference": _reference(resource, "encounter"),
        "resource_json": json.dumps(
            resource,
            ensure_ascii=False,
            separators=(",", ":"),
            sort_keys=True,
        ),
    }


class _ParquetWriters:
    def __init__(self, root: Path):
        self.root = root
        self.writers: dict[str, pq.ParquetWriter] = {}
        self.buffers: dict[str, list[dict[str, str | None]]] = {}
        self.safe_names: dict[str, str] = {}
        self.batch_size = PARQUET_BATCH_SIZE

    def write(self, resource_type: str, resource: dict[str, Any]) -> None:
        safe_type = _safe_resource_type(resource_type)
        previous = self.safe_names.get(safe_type)
        if previous is not None and previous != resource_type:
            raise ValueError(
                f"Resource type filename collision: {previous!r} and "
                f"{resource_type!r} both map to {safe_type!r}"
            )
        self.safe_names[safe_type] = resource_type

        if resource_type not in self.writers:
            directory = self.root / safe_type
            directory.mkdir(parents=True, exist_ok=True)
            path = directory / "part-00000.parquet"
            self.writers[resource_type] = pq.ParquetWriter(
                path, PARQUET_SCHEMA, compression="zstd"
            )
            self.buffers[resource_type] = []

        buffer = self.buffers[resource_type]
        buffer.append(_parquet_row(resource))
        if len(buffer) >= self.batch_size:
            self._flush(resource_type)

    def _flush(self, resource_type: str) -> None:
        buffer = self.buffers[resource_type]
        if buffer:
            table = pa.Table.from_pylist(buffer, schema=PARQUET_SCHEMA)
            self.writers[resource_type].write_table(table)
            buffer.clear()

    def close(self) -> None:
        errors: list[Exception] = []
        for resource_type, writer in self.writers.items():
            try:
                self._flush(resource_type)
            except Exception as exc:
                errors.append(exc)
            try:
                writer.close()
            except Exception as exc:
                errors.append(exc)
        if errors:
            raise RuntimeError(
                f"Failed to flush or close {len(errors)} Parquet operation(s)"
            ) from errors[0]


def _validate_archive_limits(
    members: list[zipfile.ZipInfo],
    *,
    max_members: int,
    max_member_bytes: int,
    max_total_bytes: int,
) -> None:
    if len(members) > max_members:
        raise ValueError(
            f"Archive contains {len(members)} JSON members; limit is {max_members}"
        )

    total = 0
    for member in members:
        if member.file_size < 0 or member.file_size > max_member_bytes:
            raise ValueError(
                f"ZIP member exceeds uncompressed size limit: {member.filename}"
            )
        total += member.file_size
        if total > max_total_bytes:
            raise ValueError(
                f"Total uncompressed JSON size exceeds {max_total_bytes} bytes"
            )


def export_fhir_archive(
    source_zip: Path | str,
    output_dir: Path | str,
    *,
    overwrite: bool = False,
    max_members: int = MAX_JSON_MEMBERS,
    max_member_bytes: int = MAX_MEMBER_BYTES,
    max_total_bytes: int = MAX_TOTAL_JSON_BYTES,
) -> ExportReport:
    """Export Bundle JSON, resource NDJSON, and resource Parquet datasets."""
    source = Path(source_zip).resolve()
    destination = Path(output_dir).resolve()

    if not source.is_file():
        raise FileNotFoundError(f"FHIR ZIP archive not found: {source}")

    # Prevent replacing the source itself, its parent, or a directory
    # containing the source archive.
    if (
        destination == source
        or destination in source.parents
        or source in destination.parents
    ):
        raise ValueError(
            "Output directory and source archive must not overlap."
        )

    if destination.exists() and not overwrite:
        raise FileExistsError(
            f"Output directory already exists: {destination}. "
            "Choose another directory or explicitly use --overwrite."
        )
    if destination.exists() and not destination.is_dir():
        raise NotADirectoryError(
            f"Output path exists and is not a directory: {destination}"
        )

    destination.parent.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(
        prefix=f".{destination.name}.staging-",
        dir=destination.parent,
    ))

    report = ExportReport(
        source_archive=source.name,
        output_directory=str(destination),
    )
    counts: Counter[str] = Counter()
    ndjson_handles: dict[str, Any] = {}
    ndjson_safe_names: dict[str, str] = {}
    parquet_writers = _ParquetWriters(staging / "parquet")
    started = time.perf_counter()

    try:
        json_root = staging / "json" / "fhir"
        ndjson_root = staging / "ndjson"
        json_root.mkdir(parents=True)
        ndjson_root.mkdir(parents=True)

        with zipfile.ZipFile(source, "r") as archive:
            members = [
                item for item in archive.infolist()
                if not item.is_dir()
                and item.filename.lower().endswith(".json")
            ]

            _validate_archive_limits(
                members,
                max_members=max_members,
                max_member_bytes=max_member_bytes,
                max_total_bytes=max_total_bytes,
            )

            seen_paths: set[str] = set()

            for index, member in enumerate(members, start=1):
                try:
                    relative = _safe_archive_relative_path(member.filename)
                    normalized_key = relative.as_posix().casefold()

                    if normalized_key in seen_paths:
                        report.duplicate_archive_paths += 1
                        report.errors.append(
                            f"Duplicate ZIP member path: {member.filename}"
                        )
                        continue
                    seen_paths.add(normalized_key)

                    with archive.open(member, "r") as input_stream:
                        raw = input_stream.read(max_member_bytes + 1)

                    if len(raw) > max_member_bytes:
                        raise ValueError(
                            f"ZIP member exceeds size limit: {member.filename}"
                        )

                    bundle = json.loads(raw.decode("utf-8"))

                    if not isinstance(bundle, dict) or (
                        bundle.get("resourceType") != "Bundle"
                    ):
                        report.skipped_non_bundle_json += 1
                        continue

                    entries = bundle.get("entry", [])
                    if not isinstance(entries, list):
                        raise ValueError(
                            f"Bundle entry is not an array: {member.filename}"
                        )

                    # Validate all resource records before writing this Bundle.
                    resources: list[tuple[str, dict[str, Any]]] = []
                    for entry in entries:
                        if not isinstance(entry, dict):
                            continue
                        resource = entry.get("resource")
                        if not isinstance(resource, dict):
                            continue
                        resource_type = resource.get("resourceType")
                        if not isinstance(resource_type, str) or not resource_type:
                            continue
                        safe_type = _safe_resource_type(resource_type)
                        prior = ndjson_safe_names.get(safe_type)
                        if prior is not None and prior != resource_type:
                            raise ValueError(
                                f"Resource type filename collision: "
                                f"{prior!r} and {resource_type!r}"
                            )
                        resources.append((resource_type, resource))

                    json_target = json_root / relative
                    json_target.parent.mkdir(parents=True, exist_ok=True)
                    json_target.write_bytes(raw)
                    report.json_bundle_files += 1
                    report.bundles_processed += 1

                    for resource_type, resource in resources:
                        safe_type = _safe_resource_type(resource_type)
                        ndjson_safe_names[safe_type] = resource_type
                        ndjson_path = ndjson_root / f"{safe_type}.ndjson"

                        if resource_type not in ndjson_handles:
                            ndjson_handles[resource_type] = ndjson_path.open(
                                "w", encoding="utf-8", newline="\n"
                            )

                        ndjson_handles[resource_type].write(
                            json.dumps(
                                resource,
                                ensure_ascii=False,
                                separators=(",", ":"),
                            ) + "\n"
                        )
                        parquet_writers.write(resource_type, resource)
                        counts[resource_type] += 1
                        report.resources_exported += 1

                except (
                    UnicodeDecodeError,
                    json.JSONDecodeError,
                    zipfile.BadZipFile,
                    OSError,
                    ValueError,
                ) as exc:
                    report.malformed_bundles += 1
                    report.errors.append(
                        f"{member.filename}: {type(exc).__name__}: {exc}"
                    )
                    LOGGER.warning(
                        "Could not process ZIP member %s: %s",
                        member.filename,
                        exc,
                    )

                if index % 100 == 0:
                    LOGGER.info(
                        "Processed %d/%d JSON members",
                        index,
                        len(members),
                    )

        report.ndjson_files = len(ndjson_handles)
        for handle in ndjson_handles.values():
            handle.close()
        ndjson_handles.clear()

        report.parquet_files = len(counts)
        parquet_writers.close()

        report.resource_counts = dict(sorted(counts.items()))
        report.elapsed_seconds = round(time.perf_counter() - started, 3)

        report_path = staging / "fhir_export_report.json"
        report_path.write_text(
            json.dumps(asdict(report), indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )

        backup: Path | None = None
        if destination.exists():
            backup = destination.with_name(destination.name + ".backup")
            if backup.exists():
                raise FileExistsError(
                    f"Backup path already exists: {backup}; "
                    "refusing to overwrite it."
                )
            os.replace(destination, backup)

        try:
            os.replace(staging, destination)
        except Exception:
            if backup is not None and backup.exists() and not destination.exists():
                os.replace(backup, destination)
            raise

        if backup is not None:
            shutil.rmtree(backup)

        report.output_directory = str(destination)
        LOGGER.info(
            "Export complete: %d bundles, %d resources",
            report.bundles_processed,
            report.resources_exported,
        )
        return report

    except Exception:
        for handle in ndjson_handles.values():
            try:
                handle.close()
            except Exception:
                pass
        try:
            parquet_writers.close()
        except Exception:
            pass
        shutil.rmtree(staging, ignore_errors=True)
        raise


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Export FHIR Bundles to JSON, NDJSON and Parquet."
    )
    parser.add_argument(
        "--source",
        type=Path,
        default=Path("data/raw/synthea_sample_data_fhir_r4_sep2019.zip"),
        help="Source FHIR ZIP archive.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("data/processed"),
        help="Output directory.",
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Replace existing output after a successful staged export.",
    )
    parser.add_argument("--max-members", type=int, default=MAX_JSON_MEMBERS)
    parser.add_argument(
        "--max-member-mb",
        type=int,
        default=MAX_MEMBER_BYTES // (1024 * 1024),
    )
    parser.add_argument(
        "--max-total-gb",
        type=int,
        default=MAX_TOTAL_JSON_BYTES // (1024 * 1024 * 1024),
    )
    parser.add_argument(
        "--log-level",
        default="INFO",
        choices=("DEBUG", "INFO", "WARNING", "ERROR"),
    )
    args = parser.parse_args()

    if args.max_members <= 0 or args.max_member_mb <= 0 or args.max_total_gb <= 0:
        parser.error("All archive limits must be positive integers.")

    logging.basicConfig(
        level=getattr(logging, args.log_level),
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )

    report = export_fhir_archive(
        args.source,
        args.output,
        overwrite=args.overwrite,
        max_members=args.max_members,
        max_member_bytes=args.max_member_mb * 1024 * 1024,
        max_total_bytes=args.max_total_gb * 1024 * 1024 * 1024,
    )
    print(json.dumps(asdict(report), indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
