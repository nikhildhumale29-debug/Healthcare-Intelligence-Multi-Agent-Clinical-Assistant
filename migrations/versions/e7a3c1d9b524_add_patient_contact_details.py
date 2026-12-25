"""add patient contact details; merge the pathology and appointment branches

Revision ID: e7a3c1d9b524
Revises: d1f7b3c9a658, f6b3d9e5c214
"""
from alembic import op
import sqlalchemy as sa

revision = "e7a3c1d9b524"
down_revision = ("d1f7b3c9a658", "f6b3d9e5c214")
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "patients", sa.Column("phone", sa.String(32), nullable=True), schema="clinical"
    )
    op.add_column(
        "patients", sa.Column("email", sa.String(254), nullable=True), schema="clinical"
    )
    op.add_column(
        "patients", sa.Column("address", sa.Text(), nullable=True), schema="clinical"
    )


def downgrade() -> None:
    op.drop_column("patients", "address", schema="clinical")
    op.drop_column("patients", "email", schema="clinical")
    op.drop_column("patients", "phone", schema="clinical")
