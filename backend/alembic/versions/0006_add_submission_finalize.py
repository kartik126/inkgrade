"""add finalized_at and finalized_by to submissions

Revision ID: 0006
Revises: 0005
Create Date: 2026-05-07
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0006"
down_revision = "0005"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "submissions",
        sa.Column("finalized_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "submissions",
        sa.Column(
            "finalized_by",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id"),
            nullable=True,
        ),
    )
    op.create_index("idx_submissions_finalized_at", "submissions", ["finalized_at"])


def downgrade() -> None:
    op.drop_index("idx_submissions_finalized_at", table_name="submissions")
    op.drop_column("submissions", "finalized_by")
    op.drop_column("submissions", "finalized_at")
