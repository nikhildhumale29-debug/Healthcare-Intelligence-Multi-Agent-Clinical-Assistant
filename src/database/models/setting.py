"""Small settings the admin can change."""

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from src.database.base import Base


class AppSetting(Base):
    __tablename__ = "app_settings"
    __table_args__ = {"schema": "clinical"}

    key: Mapped[str] = mapped_column(String(50), primary_key=True)
    value: Mapped[str] = mapped_column(String(254), nullable=False)
