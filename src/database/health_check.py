
"""Database connectivity health checks."""

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from src.database.connection import engine


def check_database_connection() -> bool:
    """Return True when PostgreSQL successfully executes a test query."""
    try:
        with engine.connect() as connection:
            result = connection.execute(text("SELECT 1"))
            return result.scalar_one() == 1
    except SQLAlchemyError as exc:
        raise RuntimeError(
            "PostgreSQL connectivity check failed. "
            "Check database availability and configuration."
        ) from exc
