"""Alembic environment for the healthcare database."""

from logging.config import fileConfig

from alembic import context
from sqlalchemy import create_engine, pool

import src.database.models  # noqa: F401  (registers the tables)
from src.database.base import Base
from src.database.connection import build_database_url

if context.config.config_file_name is not None:
    fileConfig(context.config.config_file_name)

SCHEMA = "clinical"


def include_name(name, type_, parent_names) -> bool:
    """Manage only the clinical schema."""
    if type_ == "schema":
        return name == SCHEMA
    return True


def run_migrations() -> None:
    if context.is_offline_mode():
        raise RuntimeError("Offline (--sql) mode is not supported.")

    engine = create_engine(build_database_url(), poolclass=pool.NullPool)
    with engine.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=Base.metadata,
            include_schemas=True,
            include_name=include_name,
            # The app user cannot create tables in the public schema.
            version_table_schema=SCHEMA,
            compare_type=True,
        )
        with context.begin_transaction():
            context.run_migrations()


run_migrations()
