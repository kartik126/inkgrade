# HTRResult ORM model — stores transcribed text per page/zone with confidence.
import uuid

import sqlalchemy as sa
from sqlalchemy import ForeignKey, Text, Numeric, String
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class HTRResult(Base):
    """One transcription result for a page zone, optionally tied to a question."""

    __tablename__ = "htr_results"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    page_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("submission_pages.id"), nullable=False, index=True
    )
    question_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("questions.id"), nullable=True, index=True
    )
    zone_index: Mapped[int | None] = mapped_column(sa.Integer, nullable=True)
    transcribed_text: Mapped[str] = mapped_column(Text, nullable=False)
    confidence_score: Mapped[float] = mapped_column(Numeric(4, 3), nullable=False)
    htr_engine_used: Mapped[str] = mapped_column(String(50), nullable=False)
    raw_response_json: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    created_at: Mapped[sa.DateTime] = mapped_column(
        sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False
    )

    page: Mapped["SubmissionPage"] = relationship("SubmissionPage")  # noqa: F821
