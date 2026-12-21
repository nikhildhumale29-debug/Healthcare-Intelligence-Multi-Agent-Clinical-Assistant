
import argparse
import json
import zipfile
from collections import Counter
from pathlib import Path


def inspect_dataset(zip_path: Path) -> dict:
    if not zip_path.exists():
        raise FileNotFoundError(f"Dataset not found: {zip_path}")

    json_files = 0
    bundle_files = 0
    standalone_files = 0
    total_resources = 0
    malformed_files = 0

    resource_counts = Counter()
    bundle_types = Counter()
    sample_resources = {}

    print(f"\nInspecting: {zip_path}")
    print(f"ZIP size: {zip_path.stat().st_size / (1024**2):.2f} MB")

    with zipfile.ZipFile(zip_path, "r") as archive:
        members = [
            item for item in archive.infolist()
            if item.filename.lower().endswith(".json")
            and not item.is_dir()
        ]

        print(f"JSON files found in archive: {len(members)}")

        for index, member in enumerate(members, start=1):
            try:
                with archive.open(member) as file:
                    data = json.load(file)

                json_files += 1
                resource_type = data.get("resourceType")

                if resource_type == "Bundle":
                    bundle_files += 1
                    bundle_types[data.get("type", "unknown")] += 1

                    entries = data.get("entry", [])

                    for entry in entries:
                        resource = entry.get("resource")

                        if not isinstance(resource, dict):
                            continue

                        kind = resource.get("resourceType", "Unknown")
                        resource_counts[kind] += 1
                        total_resources += 1

                        if kind not in sample_resources:
                            sample_resources[kind] = resource

                elif resource_type:
                    standalone_files += 1
                    resource_counts[resource_type] += 1
                    total_resources += 1

                    if resource_type not in sample_resources:
                        sample_resources[resource_type] = data

                else:
                    print(f"Warning: no resourceType: {member.filename}")

            except (json.JSONDecodeError, UnicodeDecodeError, OSError) as exc:
                malformed_files += 1
                print(f"Could not parse {member.filename}: {exc}")

            if index % 100 == 0:
                print(f"Processed {index}/{len(members)} JSON files")

    report = {
        "archive": zip_path.name,
        "json_files": json_files,
        "bundle_files": bundle_files,
        "standalone_resource_files": standalone_files,
        "total_resources": total_resources,
        "malformed_files": malformed_files,
        "bundle_types": dict(bundle_types),
        "resource_counts": dict(resource_counts.most_common()),
        "sample_resource_types": sorted(sample_resources.keys()),
    }

    return report


def main():
    parser = argparse.ArgumentParser(
        description="Inspect a Synthea FHIR R4 ZIP dataset."
    )
    parser.add_argument(
        "zip_path",
        nargs="?",
        default="data/raw/synthea_sample_data_fhir_r4_sep2019.zip",
        help="Path to the dataset ZIP file",
    )
    args = parser.parse_args()

    zip_path = Path(args.zip_path)
    report = inspect_dataset(zip_path)

    print("\n========== DATASET INVENTORY ==========")
    print(json.dumps(report, indent=2))

    output_dir = Path("reports")
    output_dir.mkdir(parents=True, exist_ok=True)

    output_file = output_dir / "dataset_inventory.json"
    output_file.write_text(
        json.dumps(report, indent=2),
        encoding="utf-8",
    )

    print(f"\nInventory saved to: {output_file}")


if __name__ == "__main__":
    main()
