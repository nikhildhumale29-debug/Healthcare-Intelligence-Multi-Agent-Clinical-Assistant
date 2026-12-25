"""add pathology role and lab reports

Revision ID: d1f7b3c9a658
Revises: c9e6a2b8f547
"""
from alembic import op
import sqlalchemy as sa

revision = "d1f7b3c9a658"
down_revision = "c9e6a2b8f547"
branch_labels = None
depends_on = None


def _role_rule(roles: str) -> None:
    op.drop_constraint(
        op.f("ck_users_role"), "users", schema="clinical", type_="check"
    )
    op.create_check_constraint(
        op.f("ck_users_role"), "users", f"role IN ({roles})", schema="clinical"
    )


def upgrade() -> None:
    _role_rule("'patient','professional','admin','pathology'")
    op.create_table(
        "lab_reports",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("patient_id", sa.Integer(), nullable=False),
        sa.Column("uploaded_by", sa.Integer(), nullable=False),
        sa.Column("test_name", sa.String(160), nullable=False),
        sa.Column("result", sa.Text(), nullable=False),
        sa.Column("report_date", sa.Date(), nullable=False),
        sa.Column("pdf_size", sa.Integer()),
        sa.Column("pdf", sa.LargeBinary()),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["patient_id"],
            ["clinical.patients.id"],
            name=op.f("fk_lab_reports_patient_id_patients"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["uploaded_by"],
            ["clinical.users.id"],
            name=op.f("fk_lab_reports_uploaded_by_users"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_lab_reports")),
        schema="clinical",
    )
    op.create_index(
        "ix_lab_reports_patient_id",
        "lab_reports",
        ["patient_id"],
        schema="clinical",
    )


def downgrade() -> None:
    op.drop_table("lab_reports", schema="clinical")
    _role_rule("'patient','professional','admin'")
