
"""Integration tests for the PostgreSQL database connection."""

from sqlalchemy import text

from src.database.connection import engine
from src.database.health_check import check_database_connection


def test_database_connection() -> None:
    assert check_database_connection() is True


def test_database_identity() -> None:
    with engine.connect() as connection:
        result = connection.execute(
            text("SELECT current_user, current_database()")
        ).one()

    assert result.current_user == "healthcare_app"
    assert result.current_database == "healthcare_intelligence"
