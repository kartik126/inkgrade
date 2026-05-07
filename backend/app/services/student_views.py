# Student-scoped read views: list submissions, build a single submission
# detail, raise a flag for teacher re-review.
import uuid
from datetime import datetime, timezone
from decimal import Decimal
from typing import Optional

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.assignment import Assignment, Question
from app.models.grading import GradingResult, StudentFeedback
from app.models.student import Student, Submission, SubmissionStatus
from app.models.student_portal import SubmissionFlag
from app.schemas.student_portal import (
    StudentCriterionBreakdown,
    StudentFeedbackBlock,
    StudentFlagRequest,
    StudentQuestionResult,
    StudentSubmissionDetail,
    StudentSubmissionListItem,
)

# Statuses that the student is allowed to see results for. We hide pending /
# processing — those have no meaningful score yet.
_VISIBLE_STATUSES = (
    SubmissionStatus.graded,
    SubmissionStatus.review_needed,
)


def _effective_score(row: GradingResult) -> Decimal:
    if row.is_overridden and row.override_score is not None:
        return Decimal(row.override_score)
    return Decimal(row.score)


async def list_submissions_for_student(
    db: AsyncSession, student: Student
) -> list[StudentSubmissionListItem]:
    """Return all assignments the student has submitted, newest first."""
    rows = (await db.execute(
        select(Submission, Assignment)
        .join(Assignment, Assignment.id == Submission.assignment_id)
        .where(Submission.student_id == student.id)
        .order_by(Submission.submitted_at.desc())
    )).all()

    items: list[StudentSubmissionListItem] = []
    for sub, assignment in rows:
        items.append(StudentSubmissionListItem(
            submission_id=sub.id,
            assignment_id=assignment.id,
            assignment_title=assignment.title,
            subject=assignment.subject,
            status=sub.status.value,
            total_score=Decimal(sub.total_score) if sub.total_score is not None else None,
            total_marks=int(assignment.total_marks),
            submitted_at=sub.submitted_at,
            graded_at=sub.graded_at,
        ))
    return items


async def get_submission_for_student(
    db: AsyncSession, student: Student, submission_id: uuid.UUID
) -> StudentSubmissionDetail:
    """Build the student-facing detail view, scrubbing teacher-only fields."""
    submission = (await db.execute(
        select(Submission).where(Submission.id == submission_id)
    )).scalar_one_or_none()

    if not submission or submission.student_id != student.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Submission not found")

    if submission.status not in _VISIBLE_STATUSES:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Submission is still {submission.status.value} — results not ready",
        )

    assignment = (await db.execute(
        select(Assignment).where(Assignment.id == submission.assignment_id)
    )).scalar_one()

    questions = (await db.execute(
        select(Question)
        .where(Question.assignment_id == assignment.id)
        .order_by(Question.order_index, Question.question_number)
    )).scalars().all()
    q_by_id = {q.id: q for q in questions}

    grading_rows = (await db.execute(
        select(GradingResult).where(GradingResult.submission_id == submission.id)
    )).scalars().all()

    # Open flags raised by this student so the UI can disable the flag button.
    open_flag_result_ids = set((await db.execute(
        select(SubmissionFlag.grading_result_id).where(
            SubmissionFlag.submission_id == submission.id,
            SubmissionFlag.student_id == student.id,
            SubmissionFlag.status == "open",
        )
    )).scalars().all())

    question_results: list[StudentQuestionResult] = []
    for row in grading_rows:
        q = q_by_id.get(row.question_id)
        if q is None:
            continue
        breakdown = [
            StudentCriterionBreakdown(
                criterion=item.get("criterion", ""),
                points_awarded=float(item.get("points_awarded", 0)),
                points_possible=float(item.get("points_possible", 0)),
                reason=item.get("reason", ""),
            )
            for item in (row.partial_credit_json or [])
        ]
        question_results.append(StudentQuestionResult(
            grading_result_id=row.id,
            question_number=q.question_number,
            question_text=q.question_text,
            max_score=Decimal(row.max_score),
            score=_effective_score(row),
            feedback=row.ai_feedback,
            partial_credit=breakdown,
            is_overridden=row.is_overridden,
            student_flag_open=row.id in open_flag_result_ids,
        ))
    question_results.sort(key=lambda r: r.question_number)

    feedback_row = (await db.execute(
        select(StudentFeedback).where(StudentFeedback.submission_id == submission.id)
    )).scalar_one_or_none()

    feedback_block: Optional[StudentFeedbackBlock] = None
    if feedback_row:
        feedback_block = StudentFeedbackBlock(
            strengths=list(feedback_row.strengths or []),
            areas_for_improvement=list(feedback_row.areas_for_improvement or []),
            overall_comment=feedback_row.overall_comment,
            suggested_topics=list(feedback_row.suggested_topics or []),
        )

    return StudentSubmissionDetail(
        submission_id=submission.id,
        assignment_id=assignment.id,
        assignment_title=assignment.title,
        subject=assignment.subject,
        status=submission.status.value,
        total_score=Decimal(submission.total_score) if submission.total_score is not None else None,
        total_marks=int(assignment.total_marks),
        submitted_at=submission.submitted_at,
        graded_at=submission.graded_at,
        finalized_at=submission.finalized_at,
        questions=question_results,
        feedback=feedback_block,
    )


async def raise_student_flag(
    db: AsyncSession, student: Student, submission_id: uuid.UUID, body: StudentFlagRequest
) -> SubmissionFlag:
    """Create a SubmissionFlag and bump the parent submission to review_needed."""
    submission = (await db.execute(
        select(Submission).where(Submission.id == submission_id)
    )).scalar_one_or_none()
    if not submission or submission.student_id != student.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Submission not found")

    if submission.finalized_at is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This submission has been finalized — flags can no longer be raised",
        )

    if body.grading_result_id is not None:
        gr = (await db.execute(
            select(GradingResult).where(GradingResult.id == body.grading_result_id)
        )).scalar_one_or_none()
        if not gr or gr.submission_id != submission.id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Grading result not found on this submission",
            )

    reason = body.reason.strip()
    if not reason:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Reason is required")

    flag = SubmissionFlag(
        submission_id=submission.id,
        grading_result_id=body.grading_result_id,
        student_id=student.id,
        reason=reason,
    )
    db.add(flag)

    # Bump the submission back to review_needed so it surfaces in the queue.
    if submission.status == SubmissionStatus.graded:
        submission.status = SubmissionStatus.review_needed

    await db.flush()
    await db.refresh(flag)
    return flag
