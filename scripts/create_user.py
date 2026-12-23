"""Create a login account. The password is typed hidden and never logged."""
from getpass import getpass
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.database.connection import SessionLocal  # noqa: E402
from src.database.models.user import ROLES  # noqa: E402
from src.database.models import Patient, User  # noqa: E402
from src.security.passwords import hash_password  # noqa: E402


def main() -> int:
    email = input("Email: ").strip().lower()
    role = input(f"Role {ROLES}: ").strip().lower()
    if "@" not in email or role not in ROLES:
        print("Invalid email or role.")
        return 1

    patient_id = None
    if role == "patient":
        entered = input("Patient id (number): ").strip()
        if not entered.isdigit():
            print("Patient id must be a number.")
            return 1
        patient_id = int(entered)
        with SessionLocal() as db:
            if db.get(Patient, patient_id) is None:
                print("No patient has that id. Use one from your data, such as 1.")
                return 1

    password = getpass("Password (12+ characters, hidden): ")
    if not 12 <= len(password) <= 128 or password != getpass("Repeat password: "):
        print("Passwords must match and be 12 to 128 characters.")
        return 1

    with SessionLocal() as db, db.begin():
        db.add(User(
            email=email,
            role=role,
            patient_id=patient_id,
            password_hash=hash_password(password),
        ))
    print(f"Created {role} account.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
