"""Save a patient's mobile number, such as +919876543210."""
from pathlib import Path
import re
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.database.connection import SessionLocal  # noqa: E402
from src.database.models import Patient  # noqa: E402


def main() -> int:
    entered = input("Patient id: ").strip()
    number = input("Mobile number with country code: ").replace(" ", "")
    if not entered.isdigit() or not re.fullmatch(r"\+[1-9]\d{7,14}", number):
        print("Use a numeric id and a number like +919876543210.")
        return 1
    with SessionLocal() as db, db.begin():
        patient = db.get(Patient, int(entered))
        if patient is None:
            print("No patient has that id.")
            return 1
        patient.phone = number
    print("Saved.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
