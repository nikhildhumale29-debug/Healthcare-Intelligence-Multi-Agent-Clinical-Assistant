"""Create demo logins for named patients and save the list to demo_accounts.csv.

For synthetic data only: the file holds plain passwords. Never commit it.
"""
import csv
from pathlib import Path
import secrets
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from sqlalchemy import select  # noqa: E402

from src.database.connection import SessionLocal  # noqa: E402
from src.database.models import Patient, User  # noqa: E402
from src.security.passwords import hash_password  # noqa: E402

OUTPUT = PROJECT_ROOT / "demo_accounts.csv"


def main() -> int:
    created = []
    new_file = not OUTPUT.exists()
    # Open the file first, so no account is saved without its password listed.
    with OUTPUT.open("a", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        with SessionLocal() as db, db.begin():
            has_account = select(User.patient_id).where(User.role == "patient")
            patients = db.scalars(
                select(Patient)
                .where(
                    Patient.display_name.is_not(None),
                    Patient.id.not_in(has_account),
                )
                .order_by(Patient.id)
            )
            for patient in patients:
                slug = patient.display_name.lower().replace(" ", ".")
                email = f"{slug}.{patient.id}@example.com"
                password = secrets.token_urlsafe(12)
                db.add(User(
                    email=email,
                    role="patient",
                    patient_id=patient.id,
                    full_name=patient.display_name,
                    password_hash=hash_password(password),
                ))
                created.append((patient.id, patient.display_name, email, password))

            if new_file:
                writer.writerow(["patient_id", "name", "email", "password"])
            writer.writerows(created)

    for patient_id, name, email, password in created:
        print(f"{patient_id:>4} | {name:<20} | {email:<34} | {password}")
    print(f"\nCreated {len(created)} accounts. List saved to {OUTPUT.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
