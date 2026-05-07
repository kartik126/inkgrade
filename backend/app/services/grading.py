# Business logic for teacher grading review, override, and finalize.
import uuid
from datetime import datetime, timezone
from decimal import Decimal

import structlog
from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.assignment import Assignment, Question
from app.models.grading import GradingResult, StudentFeedback
from app.models.htr import HTRResult
from app.models.student import Student, Submission, SubmissionPage, SubmissionStatus
from app.schemas.grading import (
    CriterionBreakdown,
    GradingOverrideRequest,
    GradingResultDetail,
    ReviewQueueItem,
    RubricCriterionDetail,
    StudentFeedbackDetail,
    SubmissionGradingResponse,
)

logger = structlog.get_logger()


# ── Internal helpers ──────────────────────────────────────────────────────────


def _effective_score(row: GradingResult) -> Decimal:
    """Return override_score when an override is set, else the AI score."""
    if row.is_overridden and row.override_score is not None:
        return Decimal(row.override_score)
    return Decimal(row.score)


async def _get_submission_for_teacher(
    db: AsyncSession, submission_id: uuid.UUID, teacher_id: uuid.UUID
) -> Submission:
    """Load the submission with assignment + student, enforcing teacher ownership."""
    result = await db.execute(
        select(Submission)
        .where(Submission.id == submission_id)
        .options(
            selectinload(Submission.student),
            selectinload(Submission.pages),
        )
    )
    submission = result.scalar_one_or_none()
    if not submission:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Submission not found")

    student = submission.student
    if student.teacher_id != teacher_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
    return submission


# ── Submission grading view ───────────────────────────────────────────────────


async def get_submission_grading(
    db: AsyncSession, submission_id: uuid.UUID, teacher_id: uuid.UUID
) -> SubmissionGradingResponse:
    """Build the full grading breakdown displayed on the review screen."""
    submission = await _get_submission_for_teacher(db, submission_id, teacher_id)

    assignment = (await db.execute(
        select(Assignment).where(Assignment.id == submission.assignment_id)
    )).scalar_one()

    questions = (await db.execute(
        select(Question)
        .where(Question.assignment_id == submission.assignment_id)
        .order_by(Question.order_index, Question.question_number)
        .options(selectinload(Question.criteria))
    )).scalars().all()
    questions_by_id = {q.id: q for q in questions}

    grading_rows = (await db.execute(
        select(GradingResult)
        .where(GradingResult.submission_id == submission.id)
    )).scalars().all()
    grading_by_question = {r.question_id: r for r in grading_rows}

    # Most recent HTR per question for this submission's pages
    page_ids = [p.id for p in submission.pages]
    htr_by_question: dict = {}
    if page_ids:
        htr_rows = (await db.execute(
            select(HTRResult)
            .where(HTRResult.page_id.in_(page_ids))
            .order_by(HTRResult.created_at.desc())
        )).scalars().all()
        for h in htr_rows:
            if h.question_id and h.question_id not in htr_by_question:
                htr_by_question[h.question_id] = h

    feedback_row = (await db.execute(
        select(StudentFeedback).where(StudentFeedback.submission_id == submission.id)
    )).scalar_one_or_none()

    results: list[GradingResultDetail] = []
    # Iterate questions (not grading rows) so ungraded questions still surface.
    for q in questions:
        gr = grading_by_question.get(q.id)
        htr = htr_by_question.get(q.id)
        if gr is None:
            continue  # haven't been graded yet — skip rather than fabricate

        breakdown_raw = gr.partial_credit_json or []
        breakdown = [
            CriterionBreakdown(**item) if isinstance(item, dict) else CriterionBreakdown.model_validate(item)
            for item in breakdown_raw
        ]
        rubric = [
            RubricCriterionDetail.model_validate(c) for c in q.criteria
        ]

        results.append(GradingResultDetail(
            id=gr.id,
            submission_id=gr.submission_id,
            question_id=gr.question_id,
            question_number=q.question_number,
            question_text=q.question_text,
            max_score=Decimal(gr.max_score),
            rubric_criteria=rubric,
            transcribed_text=htr.transcribed_text if htr else None,
            htr_confidence=Decimal(htr.confidence_score) if htr else None,
            htr_engine_used=htr.htr_engine_used if htr else None,
            score=Decimal(gr.score),
            partial_credit_breakdown=breakdown,
            ai_feedback=gr.ai_feedback,
            ai_reasoning=gr.ai_reasoning,
            confidence=Decimal(gr.confidence),
            flags=list(gr.flags or []),
            ai_provider=gr.ai_provider,
            is_overridden=gr.is_overridden,
            override_score=Decimal(gr.override_score) if gr.override_score is not None else None,
            override_reason=gr.override_reason,
            override_by=gr.override_by,
            effective_score=_effective_score(gr),
            created_at=gr.created_at,
        ))

    page_image_paths = [
        p.processed_image_path or p.original_image_path
        for p in sorted(submission.pages, key=lambda p: p.page_number)
    ]

    return SubmissionGradingResponse(
        submission_id=submission.id,
        assignment_id=assignment.id,
        assignment_title=assignment.title,
        student_id=submission.student_id,
        student_name=submission.student.name,
        student_roll_number=submission.student.roll_number,
        status=submission.status.value,
        total_score=submission.total_score,
        total_marks=assignment.total_marks,
        submitted_at=submission.submitted_at,
        graded_at=submission.graded_at,
        finalized_at=submission.finalized_at,
        page_image_paths=page_image_paths,
        results=results,
        student_feedback=(
            StudentFeedbackDetail.model_validate(feedback_row) if feedback_row else None
        ),
    )


# ── Override ──────────────────────────────────────────────────────────────────


async def override_grading_result(
    db: AsyncSession,
    grading_result_id: uuid.UUID,
    teacher_id: uuid.UUID,
    data: GradingOverrideRequest,
) -> tuple[GradingResult, Decimal]:
    """Apply (or update) a teacher override on one grading result.

    Returns the updated row along with the recomputed submission total. The
    teacher's user id is recorded in `override_by` for audit. The submission
    keeps its review status until explicitly finalized.
    """
    gr = (await db.execute(
        select(GradingResult).where(GradingResult.id == grading_result_id)
    )).scalar_one_or_none()
    if not gr:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Grading result not found")

    # Authorize via the parent submission's owning teacher.
    submission = await _get_submission_for_teacher(db, gr.submission_id, teacher_id)

    if data.override_score > Decimal(gr.max_score):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Override score cannot exceed max_score ({gr.max_score})",
        )

    gr.is_overridden = True
    gr.override_score = data.override_score
    gr.override_reason = data.override_reason
    gr.override_by = teacher_id

    # Recompute submission total using effective scores across all results.
    all_rows = (await db.execute(
        select(GradingResult).where(GradingResult.submission_id == submission.id)
    )).scalars().all()
    new_total = sum(
        (_effective_score(r) for r in all_rows),
        Decimal("0"),
    )
    submission.total_score = new_total
    await db.commit()
    await db.refresh(gr)

    logger.info(
        "grading_overridden",
        grading_result_id=str(gr.id),
        submission_id=str(submission.id),
        teacher_id=str(teacher_id),
        new_total=str(new_total),
    )
    return gr, new_total


# ── Finalize ──────────────────────────────────────────────────────────────────


async def finalize_submission(
    db: AsyncSession, submission_id: uuid.UUID, teacher_id: uuid.UUID
) -> Submission:
    """Lock in a submission as teacher-reviewed.

    Sets `finalized_at`/`finalized_by`. If the submission was flagged for
    review, transitions it to `graded` so it leaves the review queue.
    """
    submission = await _get_submission_for_teacher(db, submission_id, teacher_id)

    if submission.status not in (SubmissionStatus.graded, SubmissionStatus.review_needed):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only graded or review_needed submissions can be finalized",
        )

    submission.finalized_at = datetime.now(timezone.utc)
    submission.finalized_by = teacher_id
    if submission.status == SubmissionStatus.review_needed:
        submission.status = SubmissionStatus.graded

    await db.commit()
    await db.refresh(submission)
    logger.info(
        "submission_finalized",
        submission_id=str(submission.id),
        teacher_id=str(teacher_id),
    )
    return submission


# ── Review queue ──────────────────────────────────────────────────────────────


async def list_review_queue(
    db: AsyncSession, assignment_id: uuid.UUID, teacher_id: uuid.UUID
) -> list[ReviewQueueItem]:
    """Return submissions for an assignment that need teacher review.

    Sorted by lowest-confidence first so the teacher hits the riskiest cases
    immediately. Includes the count of flags as a secondary signal.
    """
    assignment = (await db.execute(
        select(Assignment).where(
            Assignment.id == assignment_id, Assignment.deleted_at.is_(None)
        )
    )).scalar_one_or_none()
    if not assignment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assignment not found")
    if assignment.teacher_id != teacher_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    submissions = (await db.execute(
        select(Submission)
        .where(
            Submission.assignment_id == assignment_id,
            Submission.status == SubmissionStatus.review_needed,
            Submission.finalized_at.is_(None),
        )
        .options(selectinload(Submission.student))
    )).scalars().all()

    if not submissions:
        return []

    submission_ids = [s.id for s in submissions]
    grading_rows = (await db.execute(
        select(GradingResult).where(GradingResult.submission_id.in_(submission_ids))
    )).scalars().all()

    by_submission: dict[uuid.UUID, list[GradingResult]] = {}
    for r in grading_rows:
        by_submission.setdefault(r.submission_id, []).append(r)

    items: list[ReviewQueueItem] = []
    for s in submissions:
        rows = by_submission.get(s.id, [])
        min_conf = min((Decimal(r.confidence) for r in rows), default=None)
        flag_count = sum(len(r.flags or []) for r in rows)
        items.append(ReviewQueueItem(
            submission_id=s.id,
            student_id=s.student_id,
            student_name=s.student.name,
            student_roll_number=s.student.roll_number,
            status=s.status.value,
            total_score=s.total_score,
            total_marks=assignment.total_marks,
            min_confidence=min_conf,
            flag_count=flag_count,
            submitted_at=s.submitted_at,
            graded_at=s.graded_at,
        ))

    # Lowest-confidence first; nulls (no grading rows yet) sink to the bottom.
    items.sort(key=lambda i: (i.min_confidence is None, i.min_confidence or Decimal("0")))
    return items
