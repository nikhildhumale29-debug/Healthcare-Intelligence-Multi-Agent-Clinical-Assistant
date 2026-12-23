"""create appointments

Revision ID: f6b3d9e5c214
Revises: e5a2c8d4b103
"""
from alembic import op
import sqlalchemy as sa

revision = "f6b3d9e5c214"
down_revision = "e5a2c8d4b103"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "users", sa.Column("full_name", sa.String(120)), schema="clinical"
    )
    op.add_column(
        "users",
        sa.Column("available", sa.Boolean(), server_default=sa.true(), nullable=False),
        schema="clinical",
    )
    op.create_table(
        "appointments",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("professional_id", sa.Integer(), nullable=False),
        sa.Column("patient_id", sa.Integer(), nullable=False),
        sa.Column("start_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("status", sa.String(16), nullable=False),
        sa.ForeignKeyConstraint(
            ["professional_id"],
            ["clinical.users.id"],
            name=op.f("fk_appointments_professional_id_users"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["patient_id"],
            ["clinical.patients.id"],
            name=op.f("fk_appointments_patient_id_patients"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_appointments")),
        schema="clinical",
    )
    op.create_index(
        "ix_appointments_professional_time",
        "appointments",
        ["professional_id", "start_time"],
        schema="clinical",
    )
    op.create_table(
        "appointment_log",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("appointment_id", sa.Integer(), nullable=False),
        sa.Column("action", sa.String(16), nullable=False),
        sa.Column("old_time", sa.DateTime(timezone=True)),
        sa.Column("new_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("changed_by", sa.Integer(), nullable=False),
        sa.Column(
            "changed_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["appointment_id"],
            ["clinical.appointments.id"],
            name=op.f("fk_appointment_log_appointment_id_appointments"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_appointment_log")),
        schema="clinical",
    )


def downgrade() -> None:
    op.drop_table("appointment_log", schema="clinical")
    op.drop_table("appointments", schema="clinical")
    op.drop_column("users", "available", schema="clinical")
    op.drop_column("users", "full_name", schema="clinical")
