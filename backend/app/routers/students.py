# Student and submission management routes.
import uuid

from fastapi import APIRouter, Depends, File, Query, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies import get_current_user
from app.models.user import User
from app.schemas.student import (
    PageUploadResponse,
    StudentCreate,
    StudentListResponse,
    StudentResponse,
    StudentUpdate,
    SubmissionCreate,
    SubmissionListItem,
    SubmissionResponse,
)
from app.services import student as svc

router = APIRouter(tags=["students"])


# ── Student endpoints ─────────────────────────────────────────────────────────

@router.post("/api/students", response_model=StudentResponse, status_code=status.HTTP_201_CREATED)
async def create_student(
    data: StudentCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Add a single student."""
    return await svc.create_student(db, current_user.id, data)


@router.get("/api/students", response_model=StudentListResponse)
async def list_students(
    class_name: str | None = Query(default=None),
    section: str | None = Query(default=None),
    page: int = 1,
    page_size: int = 50,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """List students, optionally filtered by class and section."""
    items, total = await svc.list_students(db, current_user.id, class_name, section, page, page_size)
    return StudentListResponse(items=items, total=total, page=page, page_size=page_size)


@router.put("/api/students/{student_id}", response_model=StudentResponse)
async def update_student(
    student_id: uuid.UUID,
    data: StudentUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Update a student's details."""
    return await svc.update_student(db, student_id, current_user.id, data)


@router.post("/api/students/bulk", status_code=status.HTTP_201_CREATED)
async def bulk_import_students(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Bulk import students from a CSV file (columns: name, roll_number, class_name, section)."""
    created, errors = await svc.bulk_import_students(db, current_user.id, file)
    return {"created": created, "errors": errors}


# ── Submission endpoints ──────────────────────────────────────────────────────

@router.post(
    "/api/assignments/{assignment_id}/submissions",
    response_model=SubmissionResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_submission(
    assignment_id: uuid.UUID,
    data: SubmissionCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Create a submission record for a student on a published assignment."""
    return await svc.create_submission(db, assignment_id, current_user.id, data)


@router.post("/api/submissions/{submission_id}/pages", response_model=PageUploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_page(
    submission_id: uuid.UUID,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Upload one image page (JPEG, PNG, HEIC, PDF) to a submission. Max 20 MB."""
    page = await svc.upload_page(db, submission_id, current_user.id, file)
    return PageUploadResponse(
        page_id=page.id,
        page_number=page.page_number,
        storage_key=page.storage_key,
        message="Page uploaded successfully",
    )


@router.get("/api/submissions/{submission_id}", response_model=SubmissionResponse)
async def get_submission(
    submission_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get a submission with all its pages."""
    return await svc.get_submission(db, submission_id, current_user.id)


@router.get("/api/assignments/{assignment_id}/submissions", response_model=list[SubmissionListItem])
async def list_submissions(
    assignment_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """List all submissions for an assignment with student info."""
    return await svc.list_submissions(db, assignment_id, current_user.id)
