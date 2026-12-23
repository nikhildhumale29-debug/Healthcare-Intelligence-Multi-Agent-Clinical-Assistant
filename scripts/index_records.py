"""Index patient records for search, then optionally ask a test question."""
import argparse
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from sqlalchemy import select  # noqa: E402

from src.database.connection import SessionLocal  # noqa: E402
from src.database.models import Patient  # noqa: E402
from src.retrieval.service import answer, index_patient, search  # noqa: E402

QUESTION = "What conditions does this patient have?"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit", type=int, default=5, help="Number of patients.")
    args = parser.parse_args()

    with SessionLocal() as db:
        ids = list(db.scalars(select(Patient.id).order_by(Patient.id).limit(args.limit)))

    for patient_id in ids:
        with SessionLocal() as db, db.begin():
            count = index_patient(db, patient_id)
        print(f"Patient {patient_id}: {count} entries indexed")

    if ids:
        with SessionLocal() as db:
            chunks = search(db, ids[0], QUESTION)
            print(f"\nTest question (patient {ids[0]}): {QUESTION}")
            print(answer(QUESTION, chunks))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
