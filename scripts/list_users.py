"""List local accounts. Passwords and hashes are never shown."""
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from sqlalchemy import select  # noqa: E402

from src.database.connection import SessionLocal  # noqa: E402
from src.database.models import User  # noqa: E402


def main() -> int:
    with SessionLocal() as db:
        for user in db.scalars(select(User).order_by(User.id)):
            print(f"{user.email} | {user.role} | patient id: {user.patient_id or '-'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
