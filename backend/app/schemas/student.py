# Pydantic schemas for students and submissions.
import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field


# ── Student ───────────────────────────────────────────────────────────────────

class StudentCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    roll_number: str = Field(..., min_length=1, max_length=50)
    class_name: str = Field(..., min_length=1, max_length=100)
    section: str = Field(..., min_length=1, max_length=50)


class StudentUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=255)
    roll_number: str | None = Field(default=None, min_length=1, max_length=50)
    class_name: str | None = Field(default=None, min_length=1, max_length=100)
    section: str | None = Field(default=None, min_length=1, max_length=50)


class StudentResponse(BaseModel):
    id: uuid.UUID
    teacher_id: uuid.UUID
    name: str
    roll_number: str
    class_name: str
    section: str
    created_at: datetime

    model_config = {"from_attributes": True}


class StudentListResponse(BaseModel):
    items: list[StudentResponse]
    total: int
    page: int
    page_size: int


# ── Submission ────────────────────────────────────────────────────────────────

class SubmissionCreate(BaseModel):
    student_id: uuid.UUID


class SubmissionPageResponse(BaseModel):
    id: uuid.UUID
    submission_id: uuid.UUID
    page_number: int
    original_image_path: str
    processed_image_path: str | None
    storage_key: str
    created_at: datetime

    model_config = {"from_attributes": True}


class SubmissionResponse(BaseModel):
    id: uuid.UUID
    assignment_id: uuid.UUID
    student_id: uuid.UUID
    status: str
    total_score: Decimal | None
    submitted_at: datetime
    graded_at: datetime | None
    pages: list[SubmissionPageResponse]

    model_config = {"from_attributes": True}


class SubmissionListItem(BaseModel):
    id: uuid.UUID
    student_id: uuid.UUID
    student_name: str
    student_roll_number: str
    status: str
    total_score: Decimal | None
    page_count: int
    submitted_at: datetime

    model_config = {"from_attributes": True}


class PageUploadResponse(BaseModel):
    page_id: uuid.UUID
    page_number: int
    storage_key: str
    message: str
