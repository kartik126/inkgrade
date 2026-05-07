# Teacher review & override routes — phase 7 backend.
import uuid

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies import get_current_user
from app.models.user import User
from app.schemas.grading import (
    GradingOverrideRequest,
    GradingOverrideResponse,
    ReviewQueueItem,
    SubmissionFinalizeResponse,
    SubmissionGradingResponse,
)
from app.services import grading as svc

router = APIRouter(tags=["grading"])


@router.get(
    "/api/submissions/{submission_id}/grading",
    response_model=SubmissionGradingResponse,
)
async def get_submission_grading(
    submission_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Return the full per-question grading breakdown for a submission."""
    return await svc.get_submission_grading(db, submission_id, current_user.id)


@router.post(
    "/api/grading/{result_id}/override",
    response_model=GradingOverrideResponse,
)
async def override_grading_result(
    result_id: uuid.UUID,
    data: GradingOverrideRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Override a single AI-graded score; recomputes the submission total."""
    gr, new_total = await svc.override_grading_result(db, result_id, current_user.id, data)
    return GradingOverrideResponse(
        grading_result_id=gr.id,
        is_overridden=gr.is_overridden,
        override_score=gr.override_score,
        override_reason=gr.override_reason,
        submission_total_score=new_total,
    )


@router.post(
    "/api/submissions/{submission_id}/finalize",
    response_model=SubmissionFinalizeResponse,
)
async def finalize_submission(
    submission_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Mark a submission as teacher-reviewed and finalized."""
    submission = await svc.finalize_submission(db, submission_id, current_user.id)
    return SubmissionFinalizeResponse(
        submission_id=submission.id,
        status=submission.status.value,
        finalized_at=submission.finalized_at,
        finalized_by=submission.finalized_by,
    )


@router.get(
    "/api/assignments/{assignment_id}/review-queue",
    response_model=list[ReviewQueueItem],
)
async def list_review_queue(
    assignment_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """List submissions flagged for review on an assignment, riskiest first."""
    return await svc.list_review_queue(db, assignment_id, current_user.id)
