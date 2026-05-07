# Unit tests for the grading review service — pure helpers + override validation.
import uuid
from datetime import datetime, timezone
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi import HTTPException

_now = datetime(2026, 5, 7, 12, 0, 0, tzinfo=timezone.utc)

from app.schemas.grading import GradingOverrideRequest
from app.services.grading import (
    _effective_score,
    list_review_queue,
    override_grading_result,
)


# ── _effective_score ─────────────────────────────────────────────────────────


def test_effective_score_uses_ai_score_by_default():
    row = SimpleNamespace(is_overridden=False, override_score=None, score=Decimal("4.5"))
    assert _effective_score(row) == Decimal("4.5")


def test_effective_score_uses_override_when_set():
    row = SimpleNamespace(is_overridden=True, override_score=Decimal("3.0"), score=Decimal("4.5"))
    assert _effective_score(row) == Decimal("3.0")


def test_effective_score_falls_back_when_overridden_flag_set_but_score_missing():
    row = SimpleNamespace(is_overridden=True, override_score=None, score=Decimal("4.5"))
    # If override_score is None, we keep the AI score — protects against bad state.
    assert _effective_score(row) == Decimal("4.5")


# ── override validation (no DB) ───────────────────────────────────────────────


def _gr_row(score=Decimal("3"), max_score=Decimal("5")):
    return SimpleNamespace(
        id=uuid.uuid4(),
        submission_id=uuid.uuid4(),
        score=score,
        max_score=max_score,
        is_overridden=False,
        override_score=None,
        override_reason=None,
        override_by=None,
    )


@pytest.mark.asyncio
async def test_override_rejects_score_above_max():
    teacher_id = uuid.uuid4()
    gr = _gr_row(max_score=Decimal("5"))

    db = AsyncMock()
    # First execute() resolves the GradingResult lookup
    gr_result = MagicMock()
    gr_result.scalar_one_or_none.return_value = gr
    # Second execute() resolves the Submission ownership check
    submission = SimpleNamespace(
        id=gr.submission_id,
        student=SimpleNamespace(teacher_id=teacher_id),
        pages=[],
    )
    sub_result = MagicMock()
    sub_result.scalar_one_or_none.return_value = submission
    db.execute.side_effect = [gr_result, sub_result]

    with pytest.raises(HTTPException) as exc:
        await override_grading_result(
            db,
            gr.id,
            teacher_id,
            GradingOverrideRequest(override_score=Decimal("6"), override_reason="too high"),
        )
    assert exc.value.status_code == 400
    assert "max_score" in exc.value.detail


@pytest.mark.asyncio
async def test_override_404_when_grading_result_missing():
    db = AsyncMock()
    miss = MagicMock()
    miss.scalar_one_or_none.return_value = None
    db.execute.return_value = miss

    with pytest.raises(HTTPException) as exc:
        await override_grading_result(
            db,
            uuid.uuid4(),
            uuid.uuid4(),
            GradingOverrideRequest(override_score=Decimal("2"), override_reason="x"),
        )
    assert exc.value.status_code == 404


@pytest.mark.asyncio
async def test_override_403_when_submission_belongs_to_other_teacher():
    teacher_id = uuid.uuid4()
    other_teacher = uuid.uuid4()
    gr = _gr_row()

    db = AsyncMock()
    gr_result = MagicMock()
    gr_result.scalar_one_or_none.return_value = gr
    submission = SimpleNamespace(
        id=gr.submission_id,
        student=SimpleNamespace(teacher_id=other_teacher),
        pages=[],
    )
    sub_result = MagicMock()
    sub_result.scalar_one_or_none.return_value = submission
    db.execute.side_effect = [gr_result, sub_result]

    with pytest.raises(HTTPException) as exc:
        await override_grading_result(
            db,
            gr.id,
            teacher_id,
            GradingOverrideRequest(override_score=Decimal("2"), override_reason="x"),
        )
    assert exc.value.status_code == 403


# ── review queue ordering ─────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_review_queue_sorts_lowest_confidence_first():
    teacher_id = uuid.uuid4()
    assignment_id = uuid.uuid4()

    assignment = SimpleNamespace(
        id=assignment_id,
        teacher_id=teacher_id,
        deleted_at=None,
        total_marks=10,
    )

    sub_a = SimpleNamespace(
        id=uuid.uuid4(),
        assignment_id=assignment_id,
        student_id=uuid.uuid4(),
        student=SimpleNamespace(name="A", roll_number="1"),
        status=SimpleNamespace(value="review_needed"),
        total_score=Decimal("7"),
        submitted_at=_now,
        graded_at=None,
        finalized_at=None,
    )
    sub_b = SimpleNamespace(
        id=uuid.uuid4(),
        assignment_id=assignment_id,
        student_id=uuid.uuid4(),
        student=SimpleNamespace(name="B", roll_number="2"),
        status=SimpleNamespace(value="review_needed"),
        total_score=Decimal("6"),
        submitted_at=_now,
        graded_at=None,
        finalized_at=None,
    )

    # B has the lowest min_confidence — should sort first.
    grading_a = SimpleNamespace(submission_id=sub_a.id, confidence=Decimal("0.9"), flags=[])
    grading_b1 = SimpleNamespace(submission_id=sub_b.id, confidence=Decimal("0.4"), flags=["low_confidence"])
    grading_b2 = SimpleNamespace(submission_id=sub_b.id, confidence=Decimal("0.65"), flags=["off_topic"])

    db = AsyncMock()
    assignment_result = MagicMock()
    assignment_result.scalar_one_or_none.return_value = assignment
    submissions_result = MagicMock()
    submissions_result.scalars.return_value.all.return_value = [sub_a, sub_b]
    grading_result = MagicMock()
    grading_result.scalars.return_value.all.return_value = [grading_a, grading_b1, grading_b2]
    db.execute.side_effect = [assignment_result, submissions_result, grading_result]

    items = await list_review_queue(db, assignment_id, teacher_id)
    assert [i.student_name for i in items] == ["B", "A"]
    assert items[0].min_confidence == Decimal("0.4")
    assert items[0].flag_count == 2


@pytest.mark.asyncio
async def test_review_queue_403_when_assignment_belongs_to_other_teacher():
    teacher_id = uuid.uuid4()
    assignment = SimpleNamespace(
        id=uuid.uuid4(),
        teacher_id=uuid.uuid4(),
        deleted_at=None,
        total_marks=10,
    )

    db = AsyncMock()
    res = MagicMock()
    res.scalar_one_or_none.return_value = assignment
    db.execute.return_value = res

    with pytest.raises(HTTPException) as exc:
        await list_review_queue(db, assignment.id, teacher_id)
    assert exc.value.status_code == 403


@pytest.mark.asyncio
async def test_review_queue_404_when_assignment_missing():
    db = AsyncMock()
    res = MagicMock()
    res.scalar_one_or_none.return_value = None
    db.execute.return_value = res

    with pytest.raises(HTTPException) as exc:
        await list_review_queue(db, uuid.uuid4(), uuid.uuid4())
    assert exc.value.status_code == 404
