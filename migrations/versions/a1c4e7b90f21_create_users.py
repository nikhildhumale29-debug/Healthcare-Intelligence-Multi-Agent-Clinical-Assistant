"""create users

Revision ID: a1c4e7b90f21
Revises: d02b213f8af6
"""
from alembic import op
import sqlalchemy as sa

revision = "a1c4e7b90f21"
down_revision = "d02b213f8af6"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("email", sa.String(length=254), nullable=False),
        sa.Column("password_hash", sa.Text(), nullable=False),
        sa.Column("role", sa.String(length=32), nullable=False),
        sa.Column("patient_id", sa.Integer(), nullable=True),
        sa.Column("active", sa.Boolean(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "role IN ('patient','professional','admin')",
            name=op.f("ck_users_role"),
        ),
        sa.CheckConstraint(
            "role <> 'patient' OR patient_id IS NOT NULL",
            name=op.f("ck_users_patient_link"),
        ),
        sa.ForeignKeyConstraint(
            ["patient_id"],
            ["clinical.patients.id"],
            name=op.f("fk_users_patient_id_patients"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_users")),
        sa.UniqueConstraint("email", name=op.f("uq_users_email")),
        schema="clinical",
    )


def downgrade() -> None:
    op.drop_table("users", schema="clinical")
