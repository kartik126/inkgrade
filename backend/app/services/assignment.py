# Business logic for assignment, question, and rubric management.
import uuid
from datetime import datetime, timezone

import structlog
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from fastapi import HTTPException, status

from app.models.assignment import Assignment, AssignmentStatus, Question, RubricCriterion
from app.schemas.assignment import AssignmentCreate, AssignmentUpdate, QuestionCreate, QuestionUpdate

logger = structlog.get_logger()


# ── Assignment ────────────────────────────────────────────────────────────────

async def create_assignment(db: AsyncSession, teacher_id: uuid.UUID, data: AssignmentCreate) -> Assignment:
    """Create a new draft assignment owned by teacher_id."""
    assignment = Assignment(
        teacher_id=teacher_id,
        title=data.title,
        subject=data.subject,
        description=data.description,
        total_marks=data.total_marks,
        status=AssignmentStatus.draft,
    )
    db.add(assignment)
    await db.commit()
    await db.refresh(assignment)
    logger.info("assignment_created", assignment_id=str(assignment.id), teacher_id=str(teacher_id))
    return assignment


async def list_assignments(
    db: AsyncSession, teacher_id: uuid.UUID, page: int = 1, page_size: int = 20
) -> tuple[list[Assignment], int]:
    """Return paginated non-deleted assignments for a teacher."""
    base = (
        select(Assignment)
        .where(Assignment.teacher_id == teacher_id, Assignment.deleted_at.is_(None))
        .order_by(Assignment.created_at.desc())
    )
    total_result = await db.execute(select(func.count()).select_from(base.subquery()))
    total = total_result.scalar_one()

    result = await db.execute(base.offset((page - 1) * page_size).limit(page_size))
    return result.scalars().all(), total


async def get_assignment(db: AsyncSession, assignment_id: uuid.UUID, teacher_id: uuid.UUID) -> Assignment:
    """Load assignment with questions+criteria. Raises 404/403 on invalid access."""
    result = await db.execute(
        select(Assignment)
        .where(Assignment.id == assignment_id, Assignment.deleted_at.is_(None))
        .options(selectinload(Assignment.questions).selectinload(Question.criteria))
    )
    assignment = result.scalar_one_or_none()
    if not assignment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assignment not found")
    if assignment.teacher_id != teacher_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
    return assignment


async def update_assignment(
    db: AsyncSession, assignment_id: uuid.UUID, teacher_id: uuid.UUID, data: AssignmentUpdate
) -> Assignment:
    """Update a draft assignment. Raises 400 if not in draft status."""
    assignment = await get_assignment(db, assignment_id, teacher_id)
    if assignment.status != AssignmentStatus.draft:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Only draft assignments can be edited")

    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(assignment, field, value)
    assignment.updated_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(assignment)
    return assignment


async def delete_assignment(db: AsyncSession, assignment_id: uuid.UUID, teacher_id: uuid.UUID) -> None:
    """Soft delete an assignment."""
    assignment = await get_assignment(db, assignment_id, teacher_id)
    assignment.deleted_at = datetime.now(timezone.utc)
    await db.commit()
    logger.info("assignment_deleted", assignment_id=str(assignment_id))


async def publish_assignment(db: AsyncSession, assignment_id: uuid.UUID, teacher_id: uuid.UUID) -> Assignment:
    """Transition assignment from draft → active. Validates total marks match."""
    assignment = await get_assignment(db, assignment_id, teacher_id)
    if assignment.status != AssignmentStatus.draft:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Only draft assignments can be published")
    if not assignment.questions:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Assignment must have at least one question")

    questions_total = sum(q.max_score for q in assignment.questions)
    if questions_total != assignment.total_marks:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Question scores total ({questions_total}) must equal assignment total marks ({assignment.total_marks})",
        )

    assignment.status = AssignmentStatus.active
    assignment.updated_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(assignment)
    logger.info("assignment_published", assignment_id=str(assignment_id))
    return assignment


# ── Questions ─────────────────────────────────────────────────────────────────

async def add_question(
    db: AsyncSession, assignment_id: uuid.UUID, teacher_id: uuid.UUID, data: QuestionCreate
) -> Question:
    """Add a question (with optional rubric criteria) to a draft assignment."""
    assignment = await get_assignment(db, assignment_id, teacher_id)
    if assignment.status != AssignmentStatus.draft:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Only draft assignments can be edited")

    question = Question(
        assignment_id=assignment_id,
        question_number=data.question_number,
        question_text=data.question_text,
        max_score=data.max_score,
        order_index=data.order_index,
    )
    db.add(question)
    await db.flush()  # get question.id before adding criteria

    for c in data.criteria:
        db.add(RubricCriterion(
            question_id=question.id,
            criterion_text=c.criterion_text,
            points=c.points,
            description=c.description,
        ))

    assignment.updated_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(question, ["criteria"])
    return question


async def update_question(
    db: AsyncSession, question_id: uuid.UUID, teacher_id: uuid.UUID, data: QuestionUpdate
) -> Question:
    """Update a question and replace its rubric criteria if provided."""
    result = await db.execute(
        select(Question)
        .where(Question.id == question_id)
        .options(selectinload(Question.criteria), selectinload(Question.assignment))
    )
    question = result.scalar_one_or_none()
    if not question:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Question not found")
    if question.assignment.teacher_id != teacher_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
    if question.assignment.status != AssignmentStatus.draft:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Only draft assignments can be edited")

    for field, value in data.model_dump(exclude_unset=True, exclude={"criteria"}).items():
        setattr(question, field, value)

    if data.criteria is not None:
        for criterion in question.criteria:
            await db.delete(criterion)
        await db.flush()
        for c in data.criteria:
            db.add(RubricCriterion(
                question_id=question.id,
                criterion_text=c.criterion_text,
                points=c.points,
                description=c.description,
            ))

    question.updated_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(question, ["criteria"])
    return question


async def delete_question(db: AsyncSession, question_id: uuid.UUID, teacher_id: uuid.UUID) -> None:
    """Remove a question from a draft assignment."""
    result = await db.execute(
        select(Question).where(Question.id == question_id).options(selectinload(Question.assignment))
    )
    question = result.scalar_one_or_none()
    if not question:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Question not found")
    if question.assignment.teacher_id != teacher_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
    if question.assignment.status != AssignmentStatus.draft:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Only draft assignments can be edited")

    await db.delete(question)
    await db.commit()
