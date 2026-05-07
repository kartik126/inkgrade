"""create grading_results and student_feedback tables

Revision ID: 0005
Revises: 0004
Create Date: 2026-05-07
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "grading_results",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("submission_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("submissions.id"), nullable=False),
        sa.Column("question_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("questions.id"), nullable=False),
        sa.Column("htr_result_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("htr_results.id"), nullable=True),
        sa.Column("score", sa.Numeric(6, 2), nullable=False),
        sa.Column("max_score", sa.Numeric(6, 2), nullable=False),
        sa.Column("partial_credit_json", postgresql.JSONB, nullable=True),
        sa.Column("ai_feedback", sa.Text, nullable=False),
        sa.Column("ai_reasoning", sa.Text, nullable=False),
        sa.Column("confidence", sa.Numeric(4, 3), nullable=False),
        sa.Column("flags", postgresql.JSONB, nullable=True),
        sa.Column("ai_provider", sa.String(50), nullable=False, server_default="gemini"),
        sa.Column("is_overridden", sa.Boolean, nullable=False, server_default=sa.text("false")),
        sa.Column("override_score", sa.Numeric(6, 2), nullable=True),
        sa.Column("override_reason", sa.Text, nullable=True),
        sa.Column("override_by", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )
    op.create_index("idx_grading_results_submission_id", "grading_results", ["submission_id"])
    op.create_index("idx_grading_results_question_id", "grading_results", ["question_id"])

    op.create_table(
        "student_feedback",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("submission_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("submissions.id"), nullable=False, unique=True),
        sa.Column("strengths", postgresql.JSONB, nullable=False),
        sa.Column("areas_for_improvement", postgresql.JSONB, nullable=False),
        sa.Column("overall_comment", sa.Text, nullable=False),
        sa.Column("suggested_topics", postgresql.JSONB, nullable=False),
        sa.Column("ai_provider", sa.String(50), nullable=False, server_default="gemini"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )
    op.create_index("idx_student_feedback_submission_id", "student_feedback", ["submission_id"])


def downgrade() -> None:
    op.drop_index("idx_student_feedback_submission_id", table_name="student_feedback")
    op.drop_table("student_feedback")
    op.drop_index("idx_grading_results_question_id", table_name="grading_results")
    op.drop_index("idx_grading_results_submission_id", table_name="grading_results")
    op.drop_table("grading_results")
