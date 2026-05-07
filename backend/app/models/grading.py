# GradingResult and StudentFeedback ORM models — outputs of the AI grading pipeline.
import uuid

import sqlalchemy as sa
from sqlalchemy import ForeignKey, String, Text, Numeric, Boolean
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class GradingResult(Base):
    """One AI-graded result per question per submission.

    Stores the raw AI score and reasoning, plus any teacher override applied
    afterwards. The effective score is `override_score` if `is_overridden` else
    `score`. Override fields stay null until a teacher edits the grade.
    """

    __tablename__ = "grading_results"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    submission_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("submissions.id"), nullable=False, index=True
    )
    question_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("questions.id"), nullable=False, index=True
    )
    htr_result_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("htr_results.id"), nullable=True
    )

    score: Mapped[float] = mapped_column(Numeric(6, 2), nullable=False)
    max_score: Mapped[float] = mapped_column(Numeric(6, 2), nullable=False)
    partial_credit_json: Mapped[list | None] = mapped_column(JSONB, nullable=True)
    ai_feedback: Mapped[str] = mapped_column(Text, nullable=False)
    ai_reasoning: Mapped[str] = mapped_column(Text, nullable=False)
    confidence: Mapped[float] = mapped_column(Numeric(4, 3), nullable=False)
    flags: Mapped[list | None] = mapped_column(JSONB, nullable=True)
    ai_provider: Mapped[str] = mapped_column(String(50), nullable=False, default="gemini")

    is_overridden: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=sa.text("false"))
    override_score: Mapped[float | None] = mapped_column(Numeric(6, 2), nullable=True)
    override_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    override_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)

    created_at: Mapped[sa.DateTime] = mapped_column(
        sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False
    )

    submission: Mapped["Submission"] = relationship("Submission")  # noqa: F821
    question: Mapped["Question"] = relationship("Question")        # noqa: F821


class StudentFeedback(Base):
    """Submission-level student-facing feedback synthesized from per-question grades."""

    __tablename__ = "student_feedback"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    submission_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("submissions.id"), nullable=False, unique=True, index=True
    )
    strengths: Mapped[list] = mapped_column(JSONB, nullable=False)
    areas_for_improvement: Mapped[list] = mapped_column(JSONB, nullable=False)
    overall_comment: Mapped[str] = mapped_column(Text, nullable=False)
    suggested_topics: Mapped[list] = mapped_column(JSONB, nullable=False)
    ai_provider: Mapped[str] = mapped_column(String(50), nullable=False, default="gemini")
    created_at: Mapped[sa.DateTime] = mapped_column(
        sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False
    )

    submission: Mapped["Submission"] = relationship("Submission")  # noqa: F821
