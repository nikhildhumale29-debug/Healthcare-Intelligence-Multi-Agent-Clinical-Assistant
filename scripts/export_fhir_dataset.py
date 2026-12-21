"""Command-line entry point for the FHIR multi-format exporter."""
from pathlib import Path
import sys

# Make the repository root importable when this file is run directly.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.ingestion.fhir_export import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main())
