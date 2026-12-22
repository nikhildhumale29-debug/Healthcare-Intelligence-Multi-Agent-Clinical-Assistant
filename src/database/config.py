
"""Database configuration loaded from environment variables."""

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class DatabaseSettings(BaseSettings):
    """Validated settings for the PostgreSQL application connection."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    db_host: str = Field(default="127.0.0.1", validation_alias="DB_HOST")
    db_port: int = Field(default=5433, validation_alias="DB_PORT", gt=0, le=65535)
    db_name: str = Field(
        default="healthcare_intelligence",
        validation_alias="DB_NAME",
    )
    db_user: str = Field(
        default="healthcare_app",
        validation_alias="DB_USER",
    )
    db_password: str = Field(validation_alias="DB_PASSWORD", min_length=1)


@lru_cache
def get_database_settings() -> DatabaseSettings:
    """Load and cache validated database settings."""
    return DatabaseSettings()
