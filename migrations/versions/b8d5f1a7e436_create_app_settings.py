"""create app settings

Revision ID: b8d5f1a7e436
Revises: a7c4e0f6d325
"""
from alembic import op
import sqlalchemy as sa

revision = "b8d5f1a7e436"
down_revision = "a7c4e0f6d325"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "app_settings",
        sa.Column("key", sa.String(50), nullable=False),
        sa.Column("value", sa.String(254), nullable=False),
        sa.PrimaryKeyConstraint("key", name=op.f("pk_app_settings")),
        schema="clinical",
    )


def downgrade() -> None:
    op.drop_table("app_settings", schema="clinical")
