# Business logic for student and submission management.
import io
import uuid
import csv
from datetime import datetime, timezone

import structlog
from fastapi import HTTPException, status, UploadFile
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.student import Student, Submission, SubmissionPage, SubmissionStatus
from app.models.assignment import Assignment
from app.schemas.student import StudentCreate, StudentUpdate, SubmissionCreate, SubmissionListItem
from app.services.storage import validate_upload, save_upload

logger = structlog.get_logger()


# ── Students ──────────────────────────────────────────────────────────────────

async def create_student(db: AsyncSession, teacher_id: uuid.UUID, data: StudentCreate) -> Student:
    """Create a single student record."""
    student = Student(teacher_id=teacher_id, **data.model_dump())
    db.add(student)
    await db.commit()
    await db.refresh(student)
    return student


async def list_students(
    db: AsyncSession,
    teacher_id: uuid.UUID,
    class_name: str | None = None,
    section: str | None = None,
    page: int = 1,
    page_size: int = 50,
) -> tuple[list[Student], int]:
    """Return paginated students, optionally filtered by class and section."""
    q = select(Student).where(Student.teacher_id == teacher_id)
    if class_name:
        q = q.where(Student.class_name == class_name)
    if section:
        q = q.where(Student.section == section)
    q = q.order_by(Student.class_name, Student.section, Student.roll_number)

    total = (await db.execute(select(func.count()).select_from(q.subquery()))).scalar_one()
    items = (await db.execute(q.offset((page - 1) * page_size).limit(page_size))).scalars().all()
    return items, total


async def get_student(db: AsyncSession, student_id: uuid.UUID, teacher_id: uuid.UUID) -> Student:
    student = (await db.execute(select(Student).where(Student.id == student_id))).scalar_one_or_none()
    if not student:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student not found")
    if student.teacher_id != teacher_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
    return student


async def update_student(
    db: AsyncSession, student_id: uuid.UUID, teacher_id: uuid.UUID, data: StudentUpdate
) -> Student:
    student = await get_student(db, student_id, teacher_id)
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(student, field, value)
    student.updated_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(student)
    return student


async def bulk_import_students(
    db: AsyncSession, teacher_id: uuid.UUID, file: UploadFile
) -> tuple[int, list[str]]:
    """
    Parse a CSV with columns: name, roll_number, class_name, section.
    Returns (created_count, list_of_errors).
    """
    content = await file.read()
    text = content.decode("utf-8-sig")  # handle BOM from Excel exports
    reader = csv.DictReader(io.StringIO(text))

    required = {"name", "roll_number", "class_name", "section"}
    if not required.issubset({f.strip().lower() for f in (reader.fieldnames or [])}):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"CSV must have columns: {', '.join(required)}",
        )

    created = 0
    errors: list[str] = []

    for i, row in enumerate(reader, start=2):
        try:
            student = Student(
                teacher_id=teacher_id,
                name=row["name"].strip(),
                roll_number=row["roll_number"].strip(),
                class_name=row["class_name"].strip(),
                section=row["section"].strip(),
            )
            db.add(student)
            created += 1
        except Exception as e:
            errors.append(f"Row {i}: {e}")

    if created:
        await db.commit()

    return created, errors


# ── Submissions ───────────────────────────────────────────────────────────────

async def _get_assignment_for_teacher(db: AsyncSession, assignment_id: uuid.UUID, teacher_id: uuid.UUID) -> Assignment:
    result = await db.execute(
        select(Assignment).where(Assignment.id == assignment_id, Assignment.deleted_at.is_(None))
    )
    assignment = result.scalar_one_or_none()
    if not assignment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assignment not found")
    if assignment.teacher_id != teacher_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
    return assignment


async def create_submission(
    db: AsyncSession,
    assignment_id: uuid.UUID,
    teacher_id: uuid.UUID,
    data: SubmissionCreate,
) -> Submission:
    """Create a pending submission for a student on an assignment."""
    assignment = await _get_assignment_for_teacher(db, assignment_id, teacher_id)
    if assignment.status == "draft":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Assignment must be published first")

    # Ensure the student belongs to this teacher
    student = (await db.execute(select(Student).where(Student.id == data.student_id))).scalar_one_or_none()
    if not student or student.teacher_id != teacher_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student not found")

    # Prevent duplicate submissions
    existing = (
        await db.execute(
            select(Submission).where(
                Submission.assignment_id == assignment_id,
                Submission.student_id == data.student_id,
            )
        )
    ).scalar_one_or_none()
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Submission already exists for this student")

    submission = Submission(assignment_id=assignment_id, student_id=data.student_id)
    db.add(submission)
    await db.commit()
    await db.refresh(submission, ["pages"])
    logger.info("submission_created", submission_id=str(submission.id))
    return submission


async def upload_page(
    db: AsyncSession,
    submission_id: uuid.UUID,
    teacher_id: uuid.UUID,
    file: UploadFile,
) -> SubmissionPage:
    """Upload one image page to a submission."""
    result = await db.execute(
        select(Submission)
        .where(Submission.id == submission_id)
        .options(selectinload(Submission.pages), selectinload(Submission.student))
    )
    submission = result.scalar_one_or_none()
    if not submission:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Submission not found")
    if submission.student.teacher_id != teacher_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    content = await file.read()
    validate_upload(file.filename or "upload", len(content), content=content)

    page_number = len(submission.pages) + 1
    storage_key, abs_path = save_upload(content, file.filename or "upload", submission.id, page_number)

    page = SubmissionPage(
        submission_id=submission.id,
        page_number=page_number,
        original_image_path=abs_path,
        storage_key=storage_key,
    )
    db.add(page)
    await db.commit()
    await db.refresh(page)
    logger.info("page_uploaded", submission_id=str(submission_id), page_number=page_number)

    # Trigger preprocessing pipeline asynchronously
    from app.workers.tasks import preprocess_submission_page
    preprocess_submission_page.delay(str(page.id))

    return page


async def get_submission(db: AsyncSession, submission_id: uuid.UUID, teacher_id: uuid.UUID) -> Submission:
    result = await db.execute(
        select(Submission)
        .where(Submission.id == submission_id)
        .options(selectinload(Submission.pages), selectinload(Submission.student))
    )
    submission = result.scalar_one_or_none()
    if not submission:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Submission not found")
    if submission.student.teacher_id != teacher_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
    return submission


async def list_submissions(
    db: AsyncSession, assignment_id: uuid.UUID, teacher_id: uuid.UUID
) -> list[SubmissionListItem]:
    """List all submissions for an assignment, joined with student info."""
    await _get_assignment_for_teacher(db, assignment_id, teacher_id)

    result = await db.execute(
        select(Submission)
        .where(Submission.assignment_id == assignment_id)
        .options(selectinload(Submission.pages), selectinload(Submission.student))
        .order_by(Submission.submitted_at.desc())
    )
    submissions = result.scalars().all()

    return [
        SubmissionListItem(
            id=s.id,
            student_id=s.student_id,
            student_name=s.student.name,
            student_roll_number=s.student.roll_number,
            status=s.status,
            total_score=s.total_score,
            page_count=len(s.pages),
            submitted_at=s.submitted_at,
        )
        for s in submissions
    ]
