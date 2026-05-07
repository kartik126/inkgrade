# Student-facing endpoints — scoped to the authenticated student only.
import uuid

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies import get_current_student
from app.models.student import Student
from app.schemas.student_portal import (
    StudentFlagRequest,
    StudentFlagResponse,
    StudentInfo,
    StudentSubmissionDetail,
    StudentSubmissionListItem,
)
from app.services.student_views import (
    get_submission_for_student,
    list_submissions_for_student,
    raise_student_flag,
)

router = APIRouter(prefix="/api/student", tags=["student-portal"])


@router.get("/me", response_model=StudentInfo)
async def me(student: Student = Depends(get_current_student)) -> Student:
    """Return the currently authenticated student."""
    return student


@router.get("/submissions", response_model=list[StudentSubmissionListItem])
async def list_my_submissions(
    student: Student = Depends(get_current_student),
    db: AsyncSession = Depends(get_db),
):
    """List the student's own submissions across all assignments, newest first."""
    return await list_submissions_for_student(db, student)


@router.get("/submissions/{submission_id}", response_model=StudentSubmissionDetail)
async def get_my_submission(
    submission_id: uuid.UUID,
    student: Student = Depends(get_current_student),
    db: AsyncSession = Depends(get_db),
):
    """Return graded results + AI feedback for one of the student's submissions."""
    return await get_submission_for_student(db, student, submission_id)


@router.post(
    "/submissions/{submission_id}/flag",
    response_model=StudentFlagResponse,
    status_code=status.HTTP_201_CREATED,
)
async def flag_my_submission(
    submission_id: uuid.UUID,
    body: StudentFlagRequest,
    student: Student = Depends(get_current_student),
    db: AsyncSession = Depends(get_db),
):
    """Flag a graded result for teacher re-review (per question or whole submission)."""
    flag = await raise_student_flag(db, student, submission_id, body)
    await db.commit()
    return flag
