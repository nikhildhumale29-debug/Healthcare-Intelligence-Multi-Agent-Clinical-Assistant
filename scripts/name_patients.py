"""Give made-up names to patients that have none."""
import argparse
from pathlib import Path
import random
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from sqlalchemy import select  # noqa: E402

from src.database.connection import SessionLocal  # noqa: E402
from src.database.models import Patient  # noqa: E402

FEMALE = ["Aarohi", "Diya", "Isha", "Kavya", "Meera", "Neha", "Priya", "Riya", "Sneha", "Tanvi"]
MALE = ["Aarav", "Aditya", "Arjun", "Karan", "Manav", "Nikhil", "Rahul", "Rohan", "Sahil", "Vivek"]
SURNAMES = ["Deshmukh", "Iyer", "Joshi", "Kulkarni", "Mehta", "Nair", "Patil", "Rao", "Shah", "Verma"]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit", type=int, default=20, help="First N patients.")
    args = parser.parse_args()

    with SessionLocal() as db, db.begin():
        patients = db.scalars(select(Patient).order_by(Patient.id).limit(args.limit))
        for patient in patients:
            if patient.display_name is None:
                first = FEMALE if patient.gender == "female" else MALE
                patient.display_name = (
                    f"{random.choice(first)} {random.choice(SURNAMES)}"
                )
            print(f"Patient {patient.id}: {patient.display_name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
