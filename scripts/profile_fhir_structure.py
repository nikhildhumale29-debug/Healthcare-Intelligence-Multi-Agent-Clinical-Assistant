
import json
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

DATASET_PATH = Path(
    "data/raw/synthea_sample_data_fhir_r4_sep2019.zip"
)

REPORT_DIR = Path("reports")
REPORT_PATH = REPORT_DIR / "fhir_structure_profile.json"


def walk_resource(value, path=""):
    """Walk nested JSON and collect reference and coding metadata."""

    if isinstance(value, dict):

        for key, child in value.items():
            child_path = f"{path}.{key}" if path else key

            if key == "reference" and isinstance(child, str):
                yield ("reference", child_path, child)

            if key == "system" and isinstance(child, str):
                yield ("system", child_path, child)

            yield from walk_resource(child, child_path)

    elif isinstance(value, list):
        for child in value:
            yield from walk_resource(child, path)


def classify_reference(reference):
    if reference.startswith("urn:uuid:"):
        return "urn_uuid"

    if reference.startswith("http://") or reference.startswith("https://"):
        return "absolute_url"

    if "/" in reference:
        return "relative_reference"

    return "other"


def inspect_structure():

    if not DATASET_PATH.exists():
        raise FileNotFoundError(DATASET_PATH)

    field_counts = defaultdict(Counter)
    reference_counts = defaultdict(Counter)
    reference_paths = defaultdict(Counter)
    coding_systems = defaultdict(Counter)

    resource_totals = Counter()
    missing_ids = Counter()
    duplicate_ids_in_bundle = Counter()
    bundle_count = 0

    print("=" * 65)
    print("FHIR RESOURCE STRUCTURE PROFILING")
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

            bundle_count += 1
            seen_ids = set()

            for entry in bundle.get("entry", []):

                resource = entry.get("resource")

                if not isinstance(resource, dict):
                    continue

                resource_type = resource.get(
                    "resourceType", "Unknown"
                )

                resource_totals[resource_type] += 1

                resource_id = resource.get("id")

                if not resource_id:
                    missing_ids[resource_type] += 1
                else:
                    identity = (resource_type, resource_id)

                    if identity in seen_ids:
                        duplicate_ids_in_bundle[resource_type] += 1

                    seen_ids.add(identity)

                # Count top-level fields.
                for field in resource.keys():
                    field_counts[resource_type][field] += 1

                # Inspect nested references and coding systems.
                for kind, path, value in walk_resource(resource):

                    if kind == "reference":
                        reference_counts[resource_type][
                            classify_reference(value)
                        ] += 1

                        reference_paths[resource_type][path] += 1

                    elif kind == "system":
                        coding_systems[resource_type][value] += 1

            if index % 100 == 0:
                print(f"Processed {index}/{len(files)} Bundles")

    # Build a compact structural profile.
    resource_profiles = {}

    for resource_type in sorted(resource_totals):

        resource_profiles[resource_type] = {
            "resource_count": resource_totals[resource_type],
            "top_level_fields": dict(
                field_counts[resource_type].most_common()
            ),
            "reference_formats": dict(
                reference_counts[resource_type]
            ),
            "reference_paths": dict(
                reference_paths[resource_type].most_common(30)
            ),
            "coding_systems": dict(
                coding_systems[resource_type].most_common(30)
            ),
            "missing_id_count": missing_ids[resource_type],
            "duplicate_ids_within_bundle": (
                duplicate_ids_in_bundle[resource_type]
            )
        }

    report = {
        "dataset": DATASET_PATH.name,
        "bundle_count": bundle_count,
        "total_resources": sum(resource_totals.values()),
        "resource_type_count": len(resource_totals),
        "resource_profiles": resource_profiles
    }

    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    REPORT_PATH.write_text(
        json.dumps(report, indent=2),
        encoding="utf-8"
    )

    print("\nFHIR STRUCTURE PROFILE COMPLETED")
    print(f"Bundles inspected: {bundle_count}")
    print(f"Resources inspected: {sum(resource_totals.values())}")
    print(f"Resource types: {len(resource_totals)}")
    print(f"Report saved: {REPORT_PATH.resolve()}")

    print("\nRESOURCE SUMMARY")

    for resource_type, count in resource_totals.most_common():
        print(f"{resource_type:30} {count:>10,}")

    return report


if __name__ == "__main__":
    inspect_structure()
