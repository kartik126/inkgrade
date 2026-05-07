# Pydantic schemas for assignment, question, and rubric request/response.
import uuid
from datetime import datetime

from pydantic import BaseModel, Field, model_validator


# ── Rubric Criterion ──────────────────────────────────────────────────────────

class RubricCriterionCreate(BaseModel):
    criterion_text: str = Field(..., min_length=1)
    points: int = Field(..., ge=1)
    description: str | None = None


class RubricCriterionResponse(BaseModel):
    id: uuid.UUID
    criterion_text: str
    points: int
    description: str | None

    model_config = {"from_attributes": True}


# ── Question ──────────────────────────────────────────────────────────────────

class QuestionCreate(BaseModel):
    question_number: int = Field(..., ge=1)
    question_text: str = Field(..., min_length=1)
    max_score: int = Field(..., ge=1)
    order_index: int = Field(default=0, ge=0)
    criteria: list[RubricCriterionCreate] = Field(default_factory=list)

    @model_validator(mode="after")
    def criteria_sum_matches_max_score(self) -> "QuestionCreate":
        if self.criteria:
            total = sum(c.points for c in self.criteria)
            if total != self.max_score:
                raise ValueError(
                    f"Rubric criteria points ({total}) must equal question max_score ({self.max_score})"
                )
        return self


class QuestionUpdate(BaseModel):
    question_number: int | None = Field(default=None, ge=1)
    question_text: str | None = Field(default=None, min_length=1)
    max_score: int | None = Field(default=None, ge=1)
    order_index: int | None = Field(default=None, ge=0)
    criteria: list[RubricCriterionCreate] | None = None

    @model_validator(mode="after")
    def criteria_sum_matches_max_score(self) -> "QuestionUpdate":
        if self.criteria is not None and self.max_score is not None:
            total = sum(c.points for c in self.criteria)
            if total != self.max_score:
                raise ValueError(
                    f"Rubric criteria points ({total}) must equal question max_score ({self.max_score})"
                )
        return self


class QuestionResponse(BaseModel):
    id: uuid.UUID
    assignment_id: uuid.UUID
    question_number: int
    question_text: str
    max_score: int
    order_index: int
    criteria: list[RubricCriterionResponse]

    model_config = {"from_attributes": True}


# ── Assignment ────────────────────────────────────────────────────────────────

class AssignmentCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=255)
    subject: str = Field(..., min_length=1, max_length=100)
    description: str | None = None
    total_marks: int = Field(..., ge=1)


class AssignmentUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=255)
    subject: str | None = Field(default=None, min_length=1, max_length=100)
    description: str | None = None
    total_marks: int | None = Field(default=None, ge=1)


class AssignmentResponse(BaseModel):
    id: uuid.UUID
    teacher_id: uuid.UUID
    title: str
    subject: str
    description: str | None
    total_marks: int
    status: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class AssignmentDetailResponse(AssignmentResponse):
    questions: list[QuestionResponse]


class AssignmentListResponse(BaseModel):
    items: list[AssignmentResponse]
    total: int
    page: int
    page_size: int
