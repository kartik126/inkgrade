# Pydantic schemas for the teacher review & override flow.
import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field


# ── Per-question grading detail ───────────────────────────────────────────────


class CriterionBreakdown(BaseModel):
    """One rubric criterion's contribution within a graded answer."""
    criterion: str
    points_awarded: float
    points_possible: float
    reason: str


class RubricCriterionDetail(BaseModel):
    """The rubric criterion as defined on the question (not the AI's read of it)."""
    id: uuid.UUID
    criterion_text: str
    points: int
    description: str | None = None

    model_config = {"from_attributes": True}


class GradingResultDetail(BaseModel):
    """Full grading record for one question, including the question text,
    rubric, transcribed answer, AI verdict, and any teacher override."""
    id: uuid.UUID
    submission_id: uuid.UUID
    question_id: uuid.UUID
    question_number: int
    question_text: str
    max_score: Decimal

    rubric_criteria: list[RubricCriterionDetail]

    transcribed_text: str | None
    htr_confidence: Decimal | None
    htr_engine_used: str | None

    score: Decimal
    partial_credit_breakdown: list[CriterionBreakdown] = Field(default_factory=list)
    ai_feedback: str
    ai_reasoning: str
    confidence: Decimal
    flags: list[str] = Field(default_factory=list)
    ai_provider: str

    is_overridden: bool
    override_score: Decimal | None
    override_reason: str | None
    override_by: uuid.UUID | None

    effective_score: Decimal  # override_score if overridden else score
    created_at: datetime


# ── Submission-level grading view ─────────────────────────────────────────────


class StudentFeedbackDetail(BaseModel):
    strengths: list[str]
    areas_for_improvement: list[str]
    overall_comment: str
    suggested_topics: list[str]

    model_config = {"from_attributes": True}


class SubmissionGradingResponse(BaseModel):
    """Full grading view consumed by the teacher review screen."""
    submission_id: uuid.UUID
    assignment_id: uuid.UUID
    assignment_title: str
    student_id: uuid.UUID
    student_name: str
    student_roll_number: str
    status: str
    total_score: Decimal | None
    total_marks: int
    submitted_at: datetime
    graded_at: datetime | None
    finalized_at: datetime | None

    page_image_paths: list[str]  # original (best) image per page, in order

    results: list[GradingResultDetail]
    student_feedback: StudentFeedbackDetail | None


# ── Override + finalize ───────────────────────────────────────────────────────


class GradingOverrideRequest(BaseModel):
    override_score: Decimal = Field(..., ge=0)
    override_reason: str = Field(..., min_length=1, max_length=2000)


class GradingOverrideResponse(BaseModel):
    grading_result_id: uuid.UUID
    is_overridden: bool
    override_score: Decimal | None
    override_reason: str | None
    submission_total_score: Decimal


class SubmissionFinalizeResponse(BaseModel):
    submission_id: uuid.UUID
    status: str
    finalized_at: datetime
    finalized_by: uuid.UUID


# ── Review queue ──────────────────────────────────────────────────────────────


class ReviewQueueItem(BaseModel):
    submission_id: uuid.UUID
    student_id: uuid.UUID
    student_name: str
    student_roll_number: str
    status: str
    total_score: Decimal | None
    total_marks: int
    min_confidence: Decimal | None  # lowest grading confidence on this submission
    flag_count: int                  # total flags across all results
    submitted_at: datetime
    graded_at: datetime | None
