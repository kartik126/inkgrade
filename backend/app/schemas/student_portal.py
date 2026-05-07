# Pydantic schemas for the student portal — student auth, submission summary,
# grading detail (re-uses pieces of the teacher response shape but stripped of
# teacher-only fields like ai_reasoning).
import uuid
from datetime import datetime
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel


# ── Student auth ───────────────────────────────────────────────────────────────


class StudentLoginRequest(BaseModel):
    roll_number: str
    class_code: str


class StudentInfo(BaseModel):
    id: uuid.UUID
    name: str
    roll_number: str
    class_name: str
    section: str

    model_config = {"from_attributes": True}


class StudentTokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    student: StudentInfo


# ── Class codes (teacher-facing) ───────────────────────────────────────────────


class ClassCodeResponse(BaseModel):
    id: uuid.UUID
    class_name: str
    section: str
    code: str
    created_at: datetime

    model_config = {"from_attributes": True}


class ClassCodeUpsertRequest(BaseModel):
    class_name: str
    section: str


# ── Student-facing submission views ────────────────────────────────────────────


class StudentSubmissionListItem(BaseModel):
    submission_id: uuid.UUID
    assignment_id: uuid.UUID
    assignment_title: str
    subject: str
    status: str
    total_score: Optional[Decimal]
    total_marks: int
    submitted_at: datetime
    graded_at: Optional[datetime]


class StudentCriterionBreakdown(BaseModel):
    criterion: str
    points_awarded: float
    points_possible: float
    reason: str


class StudentQuestionResult(BaseModel):
    grading_result_id: uuid.UUID
    question_number: int
    question_text: str
    max_score: Decimal
    score: Decimal             # effective (override or AI)
    feedback: str
    partial_credit: list[StudentCriterionBreakdown]
    is_overridden: bool
    student_flag_open: bool    # True if the student already flagged this result


class StudentFeedbackBlock(BaseModel):
    strengths: list[str]
    areas_for_improvement: list[str]
    overall_comment: str
    suggested_topics: list[str]


class StudentSubmissionDetail(BaseModel):
    submission_id: uuid.UUID
    assignment_id: uuid.UUID
    assignment_title: str
    subject: str
    status: str
    total_score: Optional[Decimal]
    total_marks: int
    submitted_at: datetime
    graded_at: Optional[datetime]
    finalized_at: Optional[datetime]
    questions: list[StudentQuestionResult]
    feedback: Optional[StudentFeedbackBlock]


# ── Flag endpoint ──────────────────────────────────────────────────────────────


class StudentFlagRequest(BaseModel):
    grading_result_id: Optional[uuid.UUID] = None
    reason: str


class StudentFlagResponse(BaseModel):
    id: uuid.UUID
    submission_id: uuid.UUID
    grading_result_id: Optional[uuid.UUID]
    reason: str
    status: str
    created_at: datetime

    model_config = {"from_attributes": True}
