"""create document chunks

Revision ID: b7d2f05c3a18
Revises: a1c4e7b90f21
"""
from alembic import op
import sqlalchemy as sa
from pgvector.sqlalchemy import Vector

revision = "b7d2f05c3a18"
down_revision = "a1c4e7b90f21"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "document_chunks",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("patient_id", sa.Integer(), nullable=False),
        sa.Column("source_type", sa.String(length=32), nullable=False),
        sa.Column("source_id", sa.Integer(), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("embedding", Vector(768), nullable=False),
        sa.ForeignKeyConstraint(
            ["patient_id"],
            ["clinical.patients.id"],
            name=op.f("fk_document_chunks_patient_id_patients"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_document_chunks")),
        schema="clinical",
    )
    op.create_index(
        "ix_document_chunks_patient_id",
        "document_chunks",
        ["patient_id"],
        schema="clinical",
    )


def downgrade() -> None:
    op.drop_table("document_chunks", schema="clinical")
