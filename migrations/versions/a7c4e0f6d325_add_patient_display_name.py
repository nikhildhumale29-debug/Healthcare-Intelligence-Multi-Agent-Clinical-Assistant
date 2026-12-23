"""add patient display name

Revision ID: a7c4e0f6d325
Revises: f6b3d9e5c214
"""
from alembic import op
import sqlalchemy as sa

revision = "a7c4e0f6d325"
down_revision = "f6b3d9e5c214"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "patients", sa.Column("display_name", sa.String(120)), schema="clinical"
    )


def downgrade() -> None:
    op.drop_column("patients", "display_name", schema="clinical")
