"""create doctor shifts

Revision ID: c9e6a2b8f547
Revises: b8d5f1a7e436
"""
from alembic import op
import sqlalchemy as sa

revision = "c9e6a2b8f547"
down_revision = "b8d5f1a7e436"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "doctor_shifts",
        sa.Column("professional_id", sa.Integer(), nullable=False),
        sa.Column("day", sa.Date(), nullable=False),
        sa.Column("start_time", sa.Time(), nullable=False),
        sa.Column("end_time", sa.Time(), nullable=False),
        sa.CheckConstraint(
            "end_time > start_time", name=op.f("ck_doctor_shifts_hours")
        ),
        sa.ForeignKeyConstraint(
            ["professional_id"],
            ["clinical.users.id"],
            name=op.f("fk_doctor_shifts_professional_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint(
            "professional_id", "day", name=op.f("pk_doctor_shifts")
        ),
        schema="clinical",
    )


def downgrade() -> None:
    op.drop_table("doctor_shifts", schema="clinical")
