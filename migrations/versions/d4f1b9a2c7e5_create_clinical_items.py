"""create clinical items

Revision ID: d4f1b9a2c7e5
Revises: c3e8a1f6d920
"""
from alembic import op
import sqlalchemy as sa

revision = "d4f1b9a2c7e5"
down_revision = "c3e8a1f6d920"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "clinical_items",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("patient_id", sa.Integer(), nullable=False),
        sa.Column("kind", sa.String(length=32), nullable=False),
        sa.Column("fhir_resource_id", sa.String(length=128), nullable=False),
        sa.Column("code", sa.String(length=128), nullable=True),
        sa.Column("display_name", sa.String(length=512), nullable=True),
        sa.Column("status", sa.String(length=64), nullable=True),
        sa.Column("event_time", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(
            ["patient_id"],
            ["clinical.patients.id"],
            name=op.f("fk_clinical_items_patient_id_patients"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_clinical_items")),
        sa.UniqueConstraint(
            "fhir_resource_id", name=op.f("uq_clinical_items_fhir_resource_id")
        ),
        schema="clinical",
    )
    op.create_index(
        "ix_clinical_items_patient_kind",
        "clinical_items",
        ["patient_id", "kind"],
        schema="clinical",
    )


def downgrade() -> None:
    op.drop_table("clinical_items", schema="clinical")
