"""Write audit events. If this fails, the request fails too."""

from sqlalchemy import text

from src.database.connection import engine

_INSERT = text(
    "INSERT INTO audit.events (user_id, action, patient_id, allowed) "
    "VALUES (:user_id, :action, :patient_id, :allowed)"
)


def record(
    action: str,
    *,
    allowed: bool,
    user_id: int | None = None,
    patient_id: int | None = None,
) -> None:
    with engine.begin() as connection:
        connection.execute(
            _INSERT,
            {
                "user_id": user_id,
                "action": action,
                "patient_id": patient_id,
                "allowed": allowed,
            },
        )
