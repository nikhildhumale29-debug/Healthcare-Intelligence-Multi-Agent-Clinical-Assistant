
import json
import zipfile

from collections import Counter, defaultdict
from pathlib import Path


# ============================================================
# CONFIGURATION
# ============================================================

DATASET_PATH = Path(
    "data/raw/synthea_sample_data_fhir_r4_sep2019.zip"
)

REPORT_DIR = Path("reports")
REPORT_PATH = REPORT_DIR / "fhir_reference_integrity.json"

MAX_EXAMPLES = 20


# ============================================================
# REFERENCE EXTRACTION
# ============================================================

def extract_references(value, path=""):
    """Extract FHIR Reference.reference values recursively."""

    if isinstance(value, dict):

        for key, child in value.items():

            current_path = (
                f"{path}.{key}" if path else key
            )

            if key == "reference" and isinstance(child, str):
                yield current_path, child

            yield from extract_references(
                child, current_path
            )

    elif isinstance(value, list):

        for child in value:
            yield from extract_references(child, path)


# ============================================================
# REFERENCE UTILITIES
# ============================================================

def normalize_reference(reference):
    """Remove version history from a reference."""

    if "/_history/" in reference:
        return reference.split("/_history/")[0]

    return reference


def classify_reference(reference):

    if reference.startswith("urn:uuid:"):
        return "urn_uuid"

    if reference.startswith("#"):
        return "contained"

    if reference.startswith(("http://", "https://")):
        return "absolute_url"

    if "/" in reference:
        return "relative"

    return "other"


# ============================================================
# MAIN ANALYSIS
# ============================================================

def analyze_references():

    if not DATASET_PATH.exists():
        raise FileNotFoundError(
            f"Dataset not found: {DATASET_PATH.resolve()}"
        )

    total_bundles = 0
    total_resources = 0
    total_references = 0

    reference_formats = Counter()
    resolved_references = Counter()
    unresolved_references = Counter()

    source_reference_counts = Counter()
    target_resource_counts = Counter()

    duplicate_full_urls = 0
    duplicate_resource_ids = 0

    unresolved_examples = []

    source_target_relationships = defaultdict(Counter)

    print("=" * 65)
    print("FHIR REFERENCE INTEGRITY ANALYSIS")
    print("=" * 65)

    with zipfile.ZipFile(DATASET_PATH, "r") as archive:

        files = [
            item for item in archive.infolist()
            if item.filename.lower().endswith(".json")
            and not item.is_dir()
        ]

        for index, item in enumerate(files, start=1):

            with archive.open(item) as file:
                bundle = json.load(file)

            if bundle.get("resourceType") != "Bundle":
                continue

            total_bundles += 1

            # ------------------------------------------------
            # BUILD BUNDLE LOOKUP MAP
            # ------------------------------------------------

            lookup = {}
            identity_lookup = {}

            entries = bundle.get("entry", [])

            for entry in entries:

                resource = entry.get("resource")

                if not isinstance(resource, dict):
                    continue

                total_resources += 1

                resource_type = resource.get(
                    "resourceType", "Unknown"
                )

                resource_id = resource.get("id")
                full_url = entry.get("fullUrl")

                if full_url:

                    if full_url in lookup:
                        duplicate_full_urls += 1

                    lookup[full_url] = resource

                if resource_id:

                    identity = (
                        resource_type,
                        resource_id
                    )

                    if identity in identity_lookup:
                        duplicate_resource_ids += 1

                    identity_lookup[identity] = resource

                    relative_key = (
                        f"{resource_type}/{resource_id}"
                    )

                    lookup.setdefault(
                        relative_key, resource
                    )

            # ------------------------------------------------
            # VALIDATE REFERENCES
            # ------------------------------------------------

            for entry in entries:

                resource = entry.get("resource")

                if not isinstance(resource, dict):
                    continue

                source_type = resource.get(
                    "resourceType", "Unknown"
                )

                source_id = resource.get("id")

                for path, reference in extract_references(
                    resource
                ):

                    total_references += 1

                    source_reference_counts[
                        source_type
                    ] += 1

                    reference_format = classify_reference(
                        reference
                    )

                    reference_formats[
                        reference_format
                    ] += 1

                    # ----------------------------------------
                    # CASE 1: CONTAINED REFERENCES
                    # ----------------------------------------

                    if reference_format == "contained":

                        contained_ids = {
                            contained.get("id")
                            for contained in resource.get(
                                "contained", []
                            )
                            if isinstance(contained, dict)
                            and contained.get("id")
                        }

                        contained_id = reference[1:]

                        if contained_id in contained_ids:

                            resolved_references[
                                "contained"
                            ] += 1

                        else:

                            unresolved_references[
                                "contained"
                            ] += 1

                            if len(unresolved_examples) < MAX_EXAMPLES:

                                unresolved_examples.append({
                                    "bundle": item.filename,
                                    "source_type": source_type,
                                    "source_id": source_id,
                                    "reference_path": path,
                                    "reference": reference,
                                    "error": (
                                        "Contained resource ID not found"
                                    )
                                })

                        continue

                    # ----------------------------------------
                    # CASE 2: BUNDLE REFERENCES
                    # ----------------------------------------

                    lookup_key = normalize_reference(
                        reference
                    )

                    target = lookup.get(lookup_key)

                    if target is not None:

                        resolved_references[
                            reference_format
                        ] += 1

                        target_type = target.get(
                            "resourceType", "Unknown"
                        )

                        target_resource_counts[
                            target_type
                        ] += 1

                        source_target_relationships[
                            source_type
                        ][target_type] += 1

                    else:

                        unresolved_references[
                            reference_format
                        ] += 1

                        if len(unresolved_examples) < MAX_EXAMPLES:

                            unresolved_examples.append({
                                "bundle": item.filename,
                                "source_type": source_type,
                                "source_id": source_id,
                                "reference_path": path,
                                "reference": reference,
                                "reference_format": reference_format
                            })

            if index % 100 == 0:

                print(
                    f"Processed {index}/{len(files)} Bundles"
                )

    # ========================================================
    # BUILD REPORT
    # ========================================================

    resolved_total = sum(
        resolved_references.values()
    )

    unresolved_total = sum(
        unresolved_references.values()
    )

    report = {

        "dataset": DATASET_PATH.name,

        "bundles_analyzed": total_bundles,

        "resources_analyzed": total_resources,

        "total_references": total_references,

        "resolved_references": resolved_total,

        "unresolved_references": unresolved_total,

        "reference_formats": dict(reference_formats),

        "resolved_by_format": dict(
            resolved_references
        ),

        "unresolved_by_format": dict(
            unresolved_references
        ),

        "references_by_source_type": dict(
            source_reference_counts
        ),

        "resolved_target_resource_types": dict(
            target_resource_counts
        ),

        "source_to_target_relationships": {
            source: dict(targets)
            for source, targets
            in source_target_relationships.items()
        },

        "duplicate_full_urls": duplicate_full_urls,

        "duplicate_resource_ids_within_bundles": (
            duplicate_resource_ids
        ),

        "unresolved_examples": unresolved_examples
    }

    # ========================================================
    # SAVE REPORT
    # ========================================================

    REPORT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    REPORT_PATH.write_text(
        json.dumps(report, indent=2),
        encoding="utf-8"
    )

    # ========================================================
    # PRINT SUMMARY
    # ========================================================

    print("\nREFERENCE INTEGRITY SUMMARY")
    print("-" * 50)

    print("Bundles:", total_bundles)
    print("Resources:", total_resources)
    print("References:", total_references)
    print("Resolved:", resolved_total)
    print("Unresolved:", unresolved_total)

    print("\nReference formats:")

    print(
        json.dumps(
            dict(reference_formats),
            indent=2
        )
    )

    print("\nResolved by format:")

    print(
        json.dumps(
            dict(resolved_references),
            indent=2
        )
    )

    print("\nUnresolved by format:")

    print(
        json.dumps(
            dict(unresolved_references),
            indent=2
        )
    )

    print("\nDuplicate fullUrls:", duplicate_full_urls)

    print(
        "Duplicate resource IDs:",
        duplicate_resource_ids
    )

    print("\nReport saved:", REPORT_PATH.resolve())

    return report


# ============================================================
# ENTRY POINT
# ============================================================

if __name__ == "__main__":
    analyze_references()
