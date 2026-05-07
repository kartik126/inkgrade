"""create students and submissions tables

Revision ID: 0003
Revises: 0002
Create Date: 2026-05-07
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "students",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("teacher_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("roll_number", sa.String(50), nullable=False),
        sa.Column("class_name", sa.String(100), nullable=False),
        sa.Column("section", sa.String(50), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )
    op.create_index("idx_students_teacher_id", "students", ["teacher_id"])
    op.create_index("idx_students_class_section", "students", ["class_name", "section"])

    op.create_table(
        "submissions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("assignment_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("assignments.id"), nullable=False),
        sa.Column("student_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("students.id"), nullable=False),
        sa.Column(
            "status",
            sa.Enum("pending", "processing", "graded", "review_needed", name="submissionstatus"),
            nullable=False,
            server_default="pending",
        ),
        sa.Column("total_score", sa.Numeric(6, 2), nullable=True),
        sa.Column("submitted_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("graded_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("idx_submissions_assignment_id", "submissions", ["assignment_id"])
    op.create_index("idx_submissions_student_id", "submissions", ["student_id"])

    op.create_table(
        "submission_pages",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("submission_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("submissions.id"), nullable=False),
        sa.Column("page_number", sa.Integer, nullable=False),
        sa.Column("original_image_path", sa.Text, nullable=False),
        sa.Column("processed_image_path", sa.Text, nullable=True),
        sa.Column("storage_key", sa.Text, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )
    op.create_index("idx_submission_pages_submission_id", "submission_pages", ["submission_id"])


def downgrade() -> None:
    op.drop_index("idx_submission_pages_submission_id", table_name="submission_pages")
    op.drop_table("submission_pages")
    op.drop_index("idx_submissions_student_id", table_name="submissions")
    op.drop_index("idx_submissions_assignment_id", table_name="submissions")
    op.drop_table("submissions")
    op.execute("DROP TYPE submissionstatus")
    op.drop_index("idx_students_class_section", table_name="students")
    op.drop_index("idx_students_teacher_id", table_name="students")
    op.drop_table("students")
