# Pydantic schemas for the analytics endpoints (Phase 8).
import uuid
from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field


# ── Dashboard summary ─────────────────────────────────────────────────────────


ActivityKind = Literal["submitted", "graded", "review_needed", "finalized"]


class ActivityItem(BaseModel):
    """A single recent-activity row on the dashboard."""
    submission_id: uuid.UUID
    student_name: str
    assignment_id: uuid.UUID
    assignment_title: str
    kind: ActivityKind
    total_score: Decimal | None
    total_marks: int
    at: datetime


class DashboardSummary(BaseModel):
    active_assignments: int
    pending_review: int
    graded_this_week: int
    total_graded: int
    avg_turnaround_minutes: float | None
    recent_activity: list[ActivityItem] = Field(default_factory=list)


# ── Assignment analytics ──────────────────────────────────────────────────────


class ScoreStats(BaseModel):
    average: float
    minimum: float
    maximum: float
    std_deviation: float
    median: float
    count: int


class ScoreBin(BaseModel):
    """One histogram bin — inclusive lower, exclusive upper, except final bin."""
    label: str          # e.g. "0–10%"
    lower_pct: int      # 0..100
    upper_pct: int
    count: int


class QuestionStat(BaseModel):
    """Per-question performance, used for both the heatmap and weakness ranking."""
    question_id: uuid.UUID
    question_number: int
    question_text: str
    max_score: float
    average_score: float
    difficulty: float       # 1 - (avg / max), 0 = trivial, 1 = nobody got points
    submission_count: int


class StudentBelowThreshold(BaseModel):
    student_id: uuid.UUID
    student_name: str
    student_roll_number: str
    submission_id: uuid.UUID
    total_score: Decimal
    total_marks: int


class AssignmentAnalytics(BaseModel):
    assignment_id: uuid.UUID
    assignment_title: str
    total_marks: int
    total_submissions: int
    graded_count: int

    score_stats: ScoreStats | None
    score_distribution: list[ScoreBin]
    question_stats: list[QuestionStat]
    weakest_question_ids: list[uuid.UUID]
    students_below_threshold: list[StudentBelowThreshold]
    threshold_pct: int                # the % of total_marks used as the cutoff


# ── Student progress ──────────────────────────────────────────────────────────


class StudentSubmissionPoint(BaseModel):
    assignment_id: uuid.UUID
    assignment_title: str
    subject: str
    total_score: Decimal | None
    total_marks: int
    score_pct: float | None
    status: str
    graded_at: datetime | None
    submitted_at: datetime


class StudentProgress(BaseModel):
    student_id: uuid.UUID
    student_name: str
    student_roll_number: str
    class_name: str
    section: str

    submissions: list[StudentSubmissionPoint]

    average_score_pct: float | None
    strengths: list[str] = Field(default_factory=list)
    areas_for_improvement: list[str] = Field(default_factory=list)
