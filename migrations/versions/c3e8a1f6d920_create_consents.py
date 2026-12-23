"""create consents

Revision ID: c3e8a1f6d920
Revises: b7d2f05c3a18
"""
from alembic import op
import sqlalchemy as sa

revision = "c3e8a1f6d920"
down_revision = "b7d2f05c3a18"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "consents",
        sa.Column("patient_id", sa.Integer(), autoincrement=False, nullable=False),
        sa.Column("sharing_allowed", sa.Boolean(), nullable=False),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["patient_id"],
            ["clinical.patients.id"],
            name=op.f("fk_consents_patient_id_patients"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("patient_id", name=op.f("pk_consents")),
        schema="clinical",
    )


def downgrade() -> None:
    op.drop_table("consents", schema="clinical")
