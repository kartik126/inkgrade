"""create class_codes and submission_flags for student portal

Revision ID: 0007
Revises: 0006
Create Date: 2026-05-07
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0007"
down_revision = "0006"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "class_codes",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("teacher_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("class_name", sa.String(100), nullable=False),
        sa.Column("section", sa.String(50), nullable=False),
        sa.Column("code", sa.String(16), nullable=False, unique=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.UniqueConstraint("teacher_id", "class_name", "section", name="uq_class_codes_class"),
    )
    op.create_index("idx_class_codes_code", "class_codes", ["code"])

    op.create_table(
        "submission_flags",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("submission_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("submissions.id"), nullable=False),
        sa.Column("grading_result_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("grading_results.id"), nullable=True),
        sa.Column("student_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("students.id"), nullable=False),
        sa.Column("reason", sa.Text, nullable=False),
        sa.Column(
            "status",
            sa.String(20),
            nullable=False,
            server_default="open",
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("resolved_by", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=True),
    )
    op.create_index("idx_submission_flags_submission", "submission_flags", ["submission_id"])
    op.create_index("idx_submission_flags_status", "submission_flags", ["status"])


def downgrade() -> None:
    op.drop_index("idx_submission_flags_status", table_name="submission_flags")
    op.drop_index("idx_submission_flags_submission", table_name="submission_flags")
    op.drop_table("submission_flags")
    op.drop_index("idx_class_codes_code", table_name="class_codes")
    op.drop_table("class_codes")
