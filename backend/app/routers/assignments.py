# Assignment and question CRUD routes — all teacher-scoped.
import uuid

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies import get_current_user
from app.models.user import User
from app.schemas.assignment import (
    AssignmentCreate,
    AssignmentDetailResponse,
    AssignmentListResponse,
    AssignmentResponse,
    AssignmentUpdate,
    QuestionCreate,
    QuestionResponse,
    QuestionUpdate,
)
from app.services import assignment as svc

router = APIRouter(prefix="/api/assignments", tags=["assignments"])


# ── Assignment endpoints ───────────────────────────────────────────────────────

@router.post("", response_model=AssignmentResponse, status_code=status.HTTP_201_CREATED)
async def create_assignment(
    data: AssignmentCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Create a new draft assignment."""
    return await svc.create_assignment(db, current_user.id, data)


@router.get("", response_model=AssignmentListResponse)
async def list_assignments(
    page: int = 1,
    page_size: int = 20,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """List all assignments for the authenticated teacher."""
    items, total = await svc.list_assignments(db, current_user.id, page, page_size)
    return AssignmentListResponse(items=items, total=total, page=page, page_size=page_size)


@router.get("/{assignment_id}", response_model=AssignmentDetailResponse)
async def get_assignment(
    assignment_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get a single assignment with all questions and rubric criteria."""
    return await svc.get_assignment(db, assignment_id, current_user.id)


@router.put("/{assignment_id}", response_model=AssignmentResponse)
async def update_assignment(
    assignment_id: uuid.UUID,
    data: AssignmentUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Update a draft assignment's metadata."""
    return await svc.update_assignment(db, assignment_id, current_user.id, data)


@router.delete("/{assignment_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_assignment(
    assignment_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Soft delete an assignment."""
    await svc.delete_assignment(db, assignment_id, current_user.id)


@router.post("/{assignment_id}/publish", response_model=AssignmentResponse)
async def publish_assignment(
    assignment_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Publish a draft assignment — validates question scores match total marks."""
    return await svc.publish_assignment(db, assignment_id, current_user.id)


# ── Question endpoints ─────────────────────────────────────────────────────────

@router.post("/{assignment_id}/questions", response_model=QuestionResponse, status_code=status.HTTP_201_CREATED)
async def add_question(
    assignment_id: uuid.UUID,
    data: QuestionCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Add a question with rubric criteria to a draft assignment."""
    return await svc.add_question(db, assignment_id, current_user.id, data)


@router.put("/questions/{question_id}", response_model=QuestionResponse)
async def update_question(
    question_id: uuid.UUID,
    data: QuestionUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Update a question and optionally replace its rubric criteria."""
    return await svc.update_question(db, question_id, current_user.id, data)


@router.delete("/questions/{question_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_question(
    question_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Remove a question from a draft assignment."""
    await svc.delete_question(db, question_id, current_user.id)
