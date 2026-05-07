# Analytics aggregation logic — dashboard summary, assignment analytics,
# student progress. Read-only; never writes to the DB.
import statistics
import uuid
from collections import Counter
from datetime import datetime, timedelta, timezone
from decimal import Decimal

import structlog
from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.assignment import Assignment, AssignmentStatus, Question
from app.models.grading import GradingResult, StudentFeedback
from app.models.student import Student, Submission, SubmissionStatus
from app.schemas.analytics import (
    ActivityItem,
    AssignmentAnalytics,
    DashboardSummary,
    QuestionStat,
    ScoreBin,
    ScoreStats,
    StudentBelowThreshold,
    StudentProgress,
    StudentSubmissionPoint,
)

logger = structlog.get_logger()


# Default cutoff: students scoring below this fraction of total_marks are
# flagged on the assignment analytics view.
DEFAULT_THRESHOLD_PCT = 40

# Histogram resolution: 10 bins of 10% width each.
HISTOGRAM_BIN_COUNT = 10

# How many recent activity rows the dashboard surfaces.
ACTIVITY_LIMIT = 10


# ── Dashboard summary ────────────────────────────────────────────────────────


async def get_dashboard_summary(
    db: AsyncSession, teacher_id: uuid.UUID
) -> DashboardSummary:
    """Compute headline stats + recent activity for the teacher's home page."""
    # Active assignments
    active_count = (await db.execute(
        select(func.count())
        .select_from(Assignment)
        .where(
            Assignment.teacher_id == teacher_id,
            Assignment.deleted_at.is_(None),
            Assignment.status == AssignmentStatus.active,
        )
    )).scalar_one()

    # All non-deleted assignments owned by the teacher — used to scope
    # submission queries below. Loading IDs only keeps the query light.
    teacher_assignment_ids = (await db.execute(
        select(Assignment.id).where(
            Assignment.teacher_id == teacher_id,
            Assignment.deleted_at.is_(None),
        )
    )).scalars().all()

    if not teacher_assignment_ids:
        return DashboardSummary(
            active_assignments=active_count,
            pending_review=0,
            graded_this_week=0,
            total_graded=0,
            avg_turnaround_minutes=None,
            recent_activity=[],
        )

    pending_review = (await db.execute(
        select(func.count())
        .select_from(Submission)
        .where(
            Submission.assignment_id.in_(teacher_assignment_ids),
            Submission.status == SubmissionStatus.review_needed,
            Submission.finalized_at.is_(None),
        )
    )).scalar_one()

    week_ago = datetime.now(timezone.utc) - timedelta(days=7)
    graded_this_week = (await db.execute(
        select(func.count())
        .select_from(Submission)
        .where(
            Submission.assignment_id.in_(teacher_assignment_ids),
            Submission.graded_at.is_not(None),
            Submission.graded_at >= week_ago,
        )
    )).scalar_one()

    total_graded = (await db.execute(
        select(func.count())
        .select_from(Submission)
        .where(
            Submission.assignment_id.in_(teacher_assignment_ids),
            Submission.graded_at.is_not(None),
        )
    )).scalar_one()

    # Average turnaround in minutes between submission and grading.
    turnaround = (await db.execute(
        select(
            func.avg(
                func.extract("epoch", Submission.graded_at - Submission.submitted_at)
            )
        ).where(
            Submission.assignment_id.in_(teacher_assignment_ids),
            Submission.graded_at.is_not(None),
        )
    )).scalar_one()
    avg_turnaround_minutes = float(turnaround) / 60.0 if turnaround is not None else None

    # Recent activity — pull recently-changed submissions and synthesize
    # an activity kind based on their state.
    recent = (await db.execute(
        select(Submission)
        .where(Submission.assignment_id.in_(teacher_assignment_ids))
        .options(selectinload(Submission.student))
        .order_by(
            func.coalesce(Submission.finalized_at, Submission.graded_at, Submission.submitted_at).desc()
        )
        .limit(ACTIVITY_LIMIT)
    )).scalars().all()

    # Need assignment titles for the activity rows; bulk-load to avoid N+1.
    assignment_titles: dict[uuid.UUID, str] = {}
    if recent:
        title_rows = (await db.execute(
            select(Assignment.id, Assignment.title).where(
                Assignment.id.in_({s.assignment_id for s in recent})
            )
        )).all()
        assignment_titles = {row[0]: row[1] for row in title_rows}

    activity: list[ActivityItem] = []
    for s in recent:
        # Pick the latest meaningful state transition — prefer finalize > grade > submit.
        if s.finalized_at:
            kind, at = "finalized", s.finalized_at
        elif s.status == SubmissionStatus.review_needed:
            kind, at = "review_needed", s.graded_at or s.submitted_at
        elif s.graded_at:
            kind, at = "graded", s.graded_at
        else:
            kind, at = "submitted", s.submitted_at

        activity.append(ActivityItem(
            submission_id=s.id,
            student_name=s.student.name,
            assignment_id=s.assignment_id,
            assignment_title=assignment_titles.get(s.assignment_id, ""),
            kind=kind,
            total_score=s.total_score,
            total_marks=0,  # filled below to avoid an extra query per row
            at=at,
        ))

    if activity:
        # Backfill total_marks from the assignments we already loaded.
        marks_rows = (await db.execute(
            select(Assignment.id, Assignment.total_marks).where(
                Assignment.id.in_({a.assignment_id for a in activity})
            )
        )).all()
        marks_by_id = {row[0]: row[1] for row in marks_rows}
        for item in activity:
            item.total_marks = marks_by_id.get(item.assignment_id, 0)

    return DashboardSummary(
        active_assignments=active_count,
        pending_review=pending_review,
        graded_this_week=graded_this_week,
        total_graded=total_graded,
        avg_turnaround_minutes=avg_turnaround_minutes,
        recent_activity=activity,
    )


# ── Assignment analytics ─────────────────────────────────────────────────────


async def _get_teacher_assignment(
    db: AsyncSession, assignment_id: uuid.UUID, teacher_id: uuid.UUID
) -> Assignment:
    assignment = (await db.execute(
        select(Assignment).where(
            Assignment.id == assignment_id, Assignment.deleted_at.is_(None)
        )
    )).scalar_one_or_none()
    if not assignment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assignment not found")
    if assignment.teacher_id != teacher_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
    return assignment


def _build_histogram(scores_pct: list[float]) -> list[ScoreBin]:
    """Bucket scores (0–100%) into 10 evenly-sized bins."""
    bins: list[ScoreBin] = []
    bin_width = 100 // HISTOGRAM_BIN_COUNT
    for i in range(HISTOGRAM_BIN_COUNT):
        lo = i * bin_width
        hi = lo + bin_width
        # Last bin is closed at the top so 100% counts.
        if i == HISTOGRAM_BIN_COUNT - 1:
            count = sum(1 for s in scores_pct if lo <= s <= hi)
        else:
            count = sum(1 for s in scores_pct if lo <= s < hi)
        bins.append(ScoreBin(
            label=f"{lo}–{hi}%",
            lower_pct=lo,
            upper_pct=hi,
            count=count,
        ))
    return bins


def _score_stats(scores: list[float]) -> ScoreStats | None:
    if not scores:
        return None
    return ScoreStats(
        average=statistics.fmean(scores),
        minimum=min(scores),
        maximum=max(scores),
        std_deviation=statistics.pstdev(scores) if len(scores) > 1 else 0.0,
        median=statistics.median(scores),
        count=len(scores),
    )


async def get_assignment_analytics(
    db: AsyncSession,
    assignment_id: uuid.UUID,
    teacher_id: uuid.UUID,
    threshold_pct: int = DEFAULT_THRESHOLD_PCT,
) -> AssignmentAnalytics:
    """Aggregate per-assignment performance for the analytics dashboard."""
    assignment = await _get_teacher_assignment(db, assignment_id, teacher_id)

    submissions = (await db.execute(
        select(Submission)
        .where(Submission.assignment_id == assignment.id)
        .options(selectinload(Submission.student))
    )).scalars().all()

    # Only graded (or graded-but-flagged) submissions contribute scores.
    scored = [
        s for s in submissions
        if s.total_score is not None
        and s.status in (SubmissionStatus.graded, SubmissionStatus.review_needed)
    ]
    raw_scores = [float(s.total_score) for s in scored]

    score_stats = _score_stats(raw_scores)

    # Convert each submission's raw score to a percentage of total_marks for the histogram.
    if assignment.total_marks > 0:
        score_pcts = [(s / assignment.total_marks) * 100 for s in raw_scores]
    else:
        score_pcts = []
    histogram = _build_histogram(score_pcts)

    # Per-question stats — pull all GradingResults for the submissions we just loaded
    # and group by question.
    submission_ids = [s.id for s in scored]
    grading_rows: list[GradingResult] = []
    if submission_ids:
        grading_rows = (await db.execute(
            select(GradingResult).where(GradingResult.submission_id.in_(submission_ids))
        )).scalars().all()

    questions = (await db.execute(
        select(Question)
        .where(Question.assignment_id == assignment.id)
        .order_by(Question.order_index, Question.question_number)
    )).scalars().all()

    rows_by_question: dict[uuid.UUID, list[GradingResult]] = {}
    for r in grading_rows:
        rows_by_question.setdefault(r.question_id, []).append(r)

    question_stats: list[QuestionStat] = []
    for q in questions:
        rows = rows_by_question.get(q.id, [])
        scores_for_q = [
            float(r.override_score if r.is_overridden and r.override_score is not None else r.score)
            for r in rows
        ]
        avg = statistics.fmean(scores_for_q) if scores_for_q else 0.0
        difficulty = 1.0 - (avg / q.max_score) if q.max_score > 0 else 0.0
        question_stats.append(QuestionStat(
            question_id=q.id,
            question_number=q.question_number,
            question_text=q.question_text,
            max_score=float(q.max_score),
            average_score=avg,
            difficulty=max(0.0, min(1.0, difficulty)),
            submission_count=len(rows),
        ))

    # Weakest = top-3 by difficulty (highest difficulty wins).
    weakest = sorted(question_stats, key=lambda q: q.difficulty, reverse=True)[:3]
    weakest_ids = [q.question_id for q in weakest if q.submission_count > 0]

    # Students below the configured threshold percentage.
    cutoff = (assignment.total_marks * threshold_pct) / 100.0
    below_threshold = [
        StudentBelowThreshold(
            student_id=s.student_id,
            student_name=s.student.name,
            student_roll_number=s.student.roll_number,
            submission_id=s.id,
            total_score=Decimal(s.total_score),
            total_marks=assignment.total_marks,
        )
        for s in scored
        if float(s.total_score) < cutoff
    ]
    below_threshold.sort(key=lambda x: float(x.total_score))

    return AssignmentAnalytics(
        assignment_id=assignment.id,
        assignment_title=assignment.title,
        total_marks=assignment.total_marks,
        total_submissions=len(submissions),
        graded_count=len(scored),
        score_stats=score_stats,
        score_distribution=histogram,
        question_stats=question_stats,
        weakest_question_ids=weakest_ids,
        students_below_threshold=below_threshold,
        threshold_pct=threshold_pct,
    )


# ── Student progress ──────────────────────────────────────────────────────────


async def get_student_progress(
    db: AsyncSession, student_id: uuid.UUID, teacher_id: uuid.UUID
) -> StudentProgress:
    """Score history + aggregated AI feedback themes for one student."""
    student = (await db.execute(
        select(Student).where(Student.id == student_id)
    )).scalar_one_or_none()
    if not student:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student not found")
    if student.teacher_id != teacher_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    submissions = (await db.execute(
        select(Submission)
        .where(Submission.student_id == student_id)
        .order_by(Submission.submitted_at.asc())
    )).scalars().all()

    if not submissions:
        return StudentProgress(
            student_id=student.id,
            student_name=student.name,
            student_roll_number=student.roll_number,
            class_name=student.class_name,
            section=student.section,
            submissions=[],
            average_score_pct=None,
            strengths=[],
            areas_for_improvement=[],
        )

    # Bulk-load assignment metadata (titles + totals + subjects).
    assignment_rows = (await db.execute(
        select(Assignment.id, Assignment.title, Assignment.subject, Assignment.total_marks).where(
            Assignment.id.in_({s.assignment_id for s in submissions})
        )
    )).all()
    assignments_by_id: dict[uuid.UUID, tuple[str, str, int]] = {
        row[0]: (row[1], row[2], row[3]) for row in assignment_rows
    }

    points: list[StudentSubmissionPoint] = []
    pcts: list[float] = []
    for s in submissions:
        meta = assignments_by_id.get(s.assignment_id)
        if not meta:
            continue
        title, subject, total_marks = meta
        score = Decimal(s.total_score) if s.total_score is not None else None
        pct = (
            (float(score) / total_marks * 100.0)
            if (score is not None and total_marks > 0)
            else None
        )
        if pct is not None:
            pcts.append(pct)
        points.append(StudentSubmissionPoint(
            assignment_id=s.assignment_id,
            assignment_title=title,
            subject=subject,
            total_score=score,
            total_marks=total_marks,
            score_pct=pct,
            status=s.status.value,
            graded_at=s.graded_at,
            submitted_at=s.submitted_at,
        ))

    avg_pct = statistics.fmean(pcts) if pcts else None

    # Aggregate the most-frequent strengths / improvements across this student's
    # StudentFeedback rows (one per graded submission).
    feedback_rows = (await db.execute(
        select(StudentFeedback).where(
            StudentFeedback.submission_id.in_([s.id for s in submissions])
        )
    )).scalars().all()

    strengths_counter: Counter = Counter()
    weaknesses_counter: Counter = Counter()
    for fb in feedback_rows:
        for s in (fb.strengths or []):
            strengths_counter[str(s).strip()] += 1
        for w in (fb.areas_for_improvement or []):
            weaknesses_counter[str(w).strip()] += 1

    top_strengths = [s for s, _ in strengths_counter.most_common(5)]
    top_weaknesses = [w for w, _ in weaknesses_counter.most_common(5)]

    return StudentProgress(
        student_id=student.id,
        student_name=student.name,
        student_roll_number=student.roll_number,
        class_name=student.class_name,
        section=student.section,
        submissions=points,
        average_score_pct=avg_pct,
        strengths=top_strengths,
        areas_for_improvement=top_weaknesses,
    )
