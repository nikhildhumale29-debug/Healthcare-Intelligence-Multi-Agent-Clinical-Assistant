"""Set a new password for a local account and remove its login lock."""
from getpass import getpass
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from sqlalchemy import select  # noqa: E402

from src.database.connection import SessionLocal  # noqa: E402
from src.database.models import User  # noqa: E402
from src.security import audit, sessions  # noqa: E402
from src.security.passwords import hash_password  # noqa: E402


def main() -> int:
    email = input("Email: ").strip().lower()
    with SessionLocal() as db, db.begin():
        user = db.scalar(select(User).where(User.email == email))
        if user is None:
            print("No account has that email. Create it with create_user.py.")
            return 1

        password = getpass("New password (12+ characters, hidden): ")
        if not 12 <= len(password) <= 128 or password != getpass("Repeat password: "):
            print("Passwords must match and be 12 to 128 characters.")
            return 1
        user.password_hash = hash_password(password)
        user_id, role, patient_id = user.id, user.role, user.patient_id

    sessions.clear_login_attempts(email)
    audit.record("password_reset", allowed=True, user_id=user_id)
    print(f"Password changed. Role: {role}. Patient id: {patient_id or '-'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
