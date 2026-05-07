# Read-only analytics routes — phase 8.
import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies import get_current_user
from app.models.user import User
from app.schemas.analytics import (
    AssignmentAnalytics,
    DashboardSummary,
    StudentProgress,
)
from app.services import analytics as svc

router = APIRouter(tags=["analytics"])


@router.get("/api/dashboard/summary", response_model=DashboardSummary)
async def dashboard_summary(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Headline stats and recent activity for the teacher's dashboard."""
    return await svc.get_dashboard_summary(db, current_user.id)


@router.get(
    "/api/assignments/{assignment_id}/analytics",
    response_model=AssignmentAnalytics,
)
async def assignment_analytics(
    assignment_id: uuid.UUID,
    threshold_pct: int = Query(default=svc.DEFAULT_THRESHOLD_PCT, ge=0, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Aggregated performance for one assignment — score stats, distribution,
    per-question difficulty, and the list of students below the threshold."""
    return await svc.get_assignment_analytics(
        db, assignment_id, current_user.id, threshold_pct=threshold_pct
    )


@router.get(
    "/api/students/{student_id}/progress",
    response_model=StudentProgress,
)
async def student_progress(
    student_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """One student's score trend across all assignments + feedback themes."""
    return await svc.get_student_progress(db, student_id, current_user.id)
