# FHIR Multi-Format Export Pipeline v1

## 1. Overview

The FHIR Multi-Format Export Pipeline reads a FHIR R4 ZIP archive one JSON Bundle at a time and exports the data into three formats:

- **JSON:** Original Bundle JSON files, preserving their ZIP-relative paths and bytes.
- **NDJSON:** One newline-delimited file per FHIR resource type, with one resource per line.
- **Parquet:** One Parquet file per resource type, containing searchable metadata and the complete original resource JSON.

The original source ZIP is never modified.

## 2. Input Dataset

Default source:

`data/raw/synthea_sample_data_fhir_r4_sep2019.zip`

Verified dataset inventory:

| Metric | Count |
|---|---:|
| FHIR Bundles | 1,180 |
| Total resources | 527,113 |
| Resource types | 19 |
| Malformed JSON files in source inventory | 0 |

## 3. Output Structure

Default output directory:

`data/processed/`

```text
data/processed/
├── json/
│   └── fhir/
├── ndjson/
│   ├── Patient.ndjson
│   ├── Observation.ndjson
│   └── ...
├── parquet/
│   ├── Patient/
│   ├── Observation/
│   └── ...
└── fhir_export_report.json
```

Each Parquet row contains:

- `resource_type`
- `resource_id`
- `subject_reference`
- `encounter_reference`
- `resource_json`

The `resource_json` field retains the complete individual FHIR resource.

The export report records resource counts, processed Bundles, output file counts, errors, and elapsed time.

## 4. Run the Exporter

Run from the project root using Python 3.13.9:

```powershell
python --version
python .\scripts\export_fhir_dataset.py
```

The default output directory must not already exist.

To intentionally replace an existing output:

```powershell
python .\scripts\export_fhir_dataset.py --overwrite
```

**Warning:** `--overwrite` replaces the complete processed output directory. Use it only when the existing output can safely be replaced.

## 5. Dependencies

The exporter uses PyArrow for Parquet generation.

Ensure `requirements.txt` includes:

```text
pyarrow>=26.0.1
```

Install project dependencies:

```powershell
python -m pip install -r requirements.txt
```

## 6. Tests

Run the exporter tests:

```powershell
python -m pytest .\tests\test_fhir_export.py -v
```

The current test suite covers normal export behavior, archive path validation, duplicate archive paths, archive size limits, and output/source path safety.

## 7. Validation Results

The verified export run produced:

| Validation | Result |
|---|---:|
| Bundles processed | 1,180 |
| Resources exported | 527,113 |
| JSON Bundle files | 1,180 |
| NDJSON files | 19 |
| Parquet files | 19 |
| NDJSON records | 527,113 |
| Parquet rows | 527,113 |
| Malformed Bundles | 0 |
| Skipped non-Bundle JSON | 0 |
| Export errors | 0 |

All 19 Parquet files were successfully opened and their row counts matched the dataset inventory.

The example run completed in 97.31 seconds. This is an observed result for the current environment, not a performance guarantee.

## 8. Archive Safety

The exporter includes safeguards for:

- POSIX and Windows-style archive path traversal.
- Duplicate normalized ZIP member paths.
- Configurable maximum JSON member count.
- Configurable maximum uncompressed size per JSON member.
- Configurable maximum total uncompressed JSON size.
- Unsafe source and output directory overlap.
- Resource-type filename sanitization and collision detection.

These safeguards reduce common archive and filesystem risks. They do not guarantee protection against every possible decompression or resource-exhaustion attack.

## 9. Scope and Limitations

- This is an ingestion/export component, not a complete FHIR R4 conformance validator.
- Original Bundle JSON and complete individual resource JSON are preserved.
- Parquet metadata columns are deliberately limited to stable common fields.
- All other resource fields remain available in `resource_json`.
- Resource references are preserved as supplied; they are not rewritten.
- Successful export and matching record counts do not establish clinical correctness or complete FHIR profile conformance.
- Malformed Bundles are recorded in the export report. Review the report before using an export if the malformed count is nonzero.

## 10. Data and Git Policy

The raw ZIP archive and generated processed healthcare data must remain outside Git.

Keep these directories ignored:

```text
data/raw/
data/processed/
```

Commit the exporter source code, tests, configuration, and documentation—not the generated healthcare records.

## 11. Related Reports

Dataset inventory:

`reports/dataset_inventory.json`

FHIR structure profile:

`reports/fhir_structure_profile.json`

FHIR reference integrity analysis:

`reports/fhir_reference_integrity.json`

These reports contain aggregate analysis and should be reviewed for patient-level information before being shared.
