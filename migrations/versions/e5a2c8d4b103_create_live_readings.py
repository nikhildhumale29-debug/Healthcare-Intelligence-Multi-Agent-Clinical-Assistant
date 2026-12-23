"""create live readings

Revision ID: e5a2c8d4b103
Revises: d4f1b9a2c7e5
"""
from alembic import op
import sqlalchemy as sa

revision = "e5a2c8d4b103"
down_revision = "d4f1b9a2c7e5"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "live_readings",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("event_id", sa.String(length=36), nullable=False),
        sa.Column("patient_id", sa.Integer(), nullable=False),
        sa.Column("metric", sa.String(length=32), nullable=False),
        sa.Column("value", sa.Float(), nullable=False),
        sa.Column("unit", sa.String(length=16), nullable=False),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["patient_id"],
            ["clinical.patients.id"],
            name=op.f("fk_live_readings_patient_id_patients"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_live_readings")),
        sa.UniqueConstraint("event_id", name=op.f("uq_live_readings_event_id")),
        schema="clinical",
    )
    op.create_index(
        "ix_live_readings_patient_time",
        "live_readings",
        ["patient_id", "recorded_at"],
        schema="clinical",
    )


def downgrade() -> None:
    op.drop_table("live_readings", schema="clinical")
