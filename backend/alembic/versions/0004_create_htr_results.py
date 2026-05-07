"""create htr_results table

Revision ID: 0004
Revises: 0003
Create Date: 2026-05-07
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "htr_results",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("page_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("submission_pages.id"), nullable=False),
        sa.Column("question_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("questions.id"), nullable=True),
        sa.Column("zone_index", sa.Integer, nullable=True),
        sa.Column("transcribed_text", sa.Text, nullable=False),
        sa.Column("confidence_score", sa.Numeric(4, 3), nullable=False),
        sa.Column("htr_engine_used", sa.String(50), nullable=False),
        sa.Column("raw_response_json", postgresql.JSONB, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )
    op.create_index("idx_htr_results_page_id", "htr_results", ["page_id"])
    op.create_index("idx_htr_results_question_id", "htr_results", ["question_id"])


def downgrade() -> None:
    op.drop_index("idx_htr_results_question_id", table_name="htr_results")
    op.drop_index("idx_htr_results_page_id", table_name="htr_results")
    op.drop_table("htr_results")
