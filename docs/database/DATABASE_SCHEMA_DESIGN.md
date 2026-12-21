# Healthcare Intelligence Platform
# PostgreSQL Database Schema Design

## 1. Purpose

Design a PostgreSQL database for storing, querying and managing Synthea FHIR R4 healthcare resources.

The database must preserve original FHIR resources while supporting efficient structured clinical queries and future AI-powered retrieval.

## 2. Design Principles

1. Preserve original FHIR JSON resources.
2. Maintain FHIR resource identifiers.
3. Preserve references between resources.
4. Support patient-level clinical queries.
5. Avoid unnecessary duplication of shared resources.
6. Support future FHIR R4 validation.
7. Maintain data provenance and auditability.
8. Keep synthetic data separate from real clinical data.

## 3. Proposed Database Tables

| Table | Purpose |
|---|---|
| patients | Patient demographics and identifiers |
| encounters | Patient healthcare encounters |
| observations | Laboratory and clinical observations |
| conditions | Patient clinical conditions |
| medication_requests | Medication orders |
| practitioners | Healthcare practitioners |
| organizations | Healthcare organizations |
| fhir_resources | Original FHIR resource JSON |
| fhir_references | Relationships between FHIR resources |
| ingestion_batches | Dataset ingestion tracking |

## 4. Core Relationships

- One patient can have multiple encounters.
- One patient can have multiple observations.
- One patient can have multiple conditions.
- One patient can have multiple medication requests.
- One encounter can have multiple observations.
- One encounter can have multiple medication requests.
- Practitioners can participate in multiple encounters.
- Organizations can be associated with multiple encounters.

## 5. Proposed Database Structure

### 5.1 patients

| Column | Type | Description |
|---|---|---|
| id | UUID | Internal primary key |
| fhir_id | VARCHAR | Original FHIR resource ID |
| gender | VARCHAR | Patient gender |
| birth_date | DATE | Date of birth |
| deceased_datetime | TIMESTAMP | Death date, if available |
| resource_json | JSONB | Original Patient resource |
| created_at | TIMESTAMP | Record creation time |

### 5.2 encounters

| Column | Type | Description |
|---|---|---|
| id | UUID | Internal primary key |
| fhir_id | VARCHAR | Original FHIR ID |
| patient_id | UUID | Patient foreign key |
| status | VARCHAR | Encounter status |
| encounter_class | VARCHAR | Encounter class |
| start_datetime | TIMESTAMP | Encounter start |
| end_datetime | TIMESTAMP | Encounter end |
| organization_id | UUID | Organization reference |
| resource_json | JSONB | Original FHIR resource |

### 5.3 observations

| Column | Type | Description |
|---|---|---|
| id | UUID | Internal primary key |
| fhir_id | VARCHAR | Original FHIR ID |
| patient_id | UUID | Patient foreign key |
| encounter_id | UUID | Encounter foreign key |
| status | VARCHAR | Observation status |
| code | VARCHAR | Clinical observation code |
| code_system | VARCHAR | Coding system |
| effective_datetime | TIMESTAMP | Observation date |
| value_quantity | NUMERIC | Numeric result |
| unit | VARCHAR | Measurement unit |
| resource_json | JSONB | Original FHIR resource |

### 5.4 conditions

| Column | Type | Description |
|---|---|---|
| id | UUID | Internal primary key |
| fhir_id | VARCHAR | Original FHIR ID |
| patient_id | UUID | Patient foreign key |
| encounter_id | UUID | Encounter foreign key |
| clinical_status | VARCHAR | Clinical status |
| verification_status | VARCHAR | Verification status |
| code | VARCHAR | Condition code |
| code_system | VARCHAR | Coding system |
| onset_datetime | TIMESTAMP | Onset date |
| resource_json | JSONB | Original FHIR resource |

### 5.5 medication_requests

| Column | Type | Description |
|---|---|---|
| id | UUID | Internal primary key |
| fhir_id | VARCHAR | Original FHIR ID |
| patient_id | UUID | Patient foreign key |
| encounter_id | UUID | Encounter foreign key |
| status | VARCHAR | Medication request status |
| intent | VARCHAR | Request intent |
| medication_code | VARCHAR | Medication code |
| medication_system | VARCHAR | Coding system |
| authored_on | TIMESTAMP | Order date |
| resource_json | JSONB | Original FHIR resource |

### 5.6 practitioners

| Column | Type | Description |
|---|---|---|
| id | UUID | Internal primary key |
| fhir_id | VARCHAR | Original FHIR ID |
| active | BOOLEAN | Active status |
| name | JSONB | Practitioner name |
| resource_json | JSONB | Original FHIR resource |

### 5.7 organizations

| Column | Type | Description |
|---|---|---|
| id | UUID | Internal primary key |
| fhir_id | VARCHAR | Original FHIR ID |
| name | VARCHAR | Organization name |
| active | BOOLEAN | Active status |
| resource_json | JSONB | Original FHIR resource |

### 5.8 fhir_resources

This table preserves every original FHIR resource.

| Column | Type | Description |
|---|---|---|
| id | UUID | Internal primary key |
| resource_type | VARCHAR | FHIR resource type |
| fhir_id | VARCHAR | Original FHIR ID |
| bundle_id | UUID | Source Bundle |
| full_url | TEXT | Bundle entry fullUrl |
| resource_json | JSONB | Original resource |
| created_at | TIMESTAMP | Ingestion timestamp |

Unique identity should be enforced using the appropriate dataset and source scope, not by assuming that an FHIR resource ID is globally unique.

### 5.9 fhir_references

| Column | Type | Description |
|---|---|---|
| id | UUID | Internal primary key |
| source_resource_id | UUID | Source resource |
| target_resource_id | UUID | Resolved target resource |
| reference_path | TEXT | Original JSON path |
| reference_value | TEXT | Original reference value |
| reference_type | VARCHAR | Reference format |

### 5.10 ingestion_batches

| Column | Type | Description |
|---|---|---|
| id | UUID | Primary key |
| source_filename | VARCHAR | Dataset filename |
| status | VARCHAR | Processing status |
| total_resources | INTEGER | Resources processed |
| successful_resources | INTEGER | Successfully ingested |
| failed_resources | INTEGER | Failed resources |
| started_at | TIMESTAMP | Start time |
| completed_at | TIMESTAMP | Completion time |

## 6. Indexing Strategy

Proposed indexes:

- patients.fhir_id
- encounters.fhir_id
- encounters.patient_id
- observations.patient_id
- observations.encounter_id
- observations.code
- observations.effective_datetime
- conditions.patient_id
- medication_requests.patient_id
- fhir_resources.resource_type
- fhir_resources.fhir_id
- fhir_references.source_resource_id
- fhir_references.target_resource_id

Use JSONB indexes selectively after evaluating actual query patterns.

## 7. Data Ingestion Strategy

1. Read source ZIP files.
2. Parse FHIR transaction Bundles.
3. Preserve original Bundle and resource information.
4. Extract resource identifiers.
5. Resolve Bundle-local references using fullUrl.
6. Normalize supported clinical resources.
7. Insert records into PostgreSQL.
8. Record ingestion status.
9. Validate resource counts and relationships.
10. Generate an ingestion report.

## 8. Important Technical Decisions

- PostgreSQL is the primary structured data store.
- JSONB preserves the original FHIR resource representation.
- UUIDs are used for internal database primary keys.
- FHIR IDs are retained separately.
- Bundle and dataset provenance must be preserved.
- Shared resources such as Practitioner and Organization require deduplication within the appropriate source scope.
- Database constraints must prevent invalid relationships.
- The initial implementation uses synthetic Synthea data.

## 9. Future Extensions

- FHIR R4 profile validation.
- PostgreSQL row-level security.
- Multi-tenant access controls.
- Terminology services.
- Audit logging.
- Event-driven ingestion.
- Vector search integration.
- Clinical RAG and multi-agent workflows.

## 10. Design Status

Status: Proposed.

This schema requires implementation review and validation against the complete dataset before production deployment.