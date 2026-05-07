# Unit tests for the analytics service — focused on pure helpers and
# auth gating. End-to-end aggregation requires real DB rows.
import uuid
from datetime import datetime, timezone
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi import HTTPException

from app.services.analytics import (
    DEFAULT_THRESHOLD_PCT,
    HISTOGRAM_BIN_COUNT,
    _build_histogram,
    _score_stats,
    get_assignment_analytics,
    get_student_progress,
)


# ── _score_stats ──────────────────────────────────────────────────────────────


def test_score_stats_empty_returns_none():
    assert _score_stats([]) is None


def test_score_stats_single_entry():
    s = _score_stats([7.0])
    assert s is not None
    assert s.average == 7.0
    assert s.minimum == 7.0
    assert s.maximum == 7.0
    assert s.median == 7.0
    assert s.std_deviation == 0.0
    assert s.count == 1


def test_score_stats_multiple():
    s = _score_stats([6, 8, 10, 4, 7])
    assert s is not None
    assert s.average == pytest.approx(7.0)
    assert s.minimum == 4
    assert s.maximum == 10
    assert s.median == 7
    assert s.count == 5
    assert s.std_deviation > 0


# ── _build_histogram ──────────────────────────────────────────────────────────


def test_histogram_has_ten_bins():
    bins = _build_histogram([])
    assert len(bins) == HISTOGRAM_BIN_COUNT
    assert all(b.count == 0 for b in bins)


def test_histogram_bins_are_contiguous():
    bins = _build_histogram([])
    for b, b_next in zip(bins, bins[1:]):
        assert b.upper_pct == b_next.lower_pct


def test_histogram_bucketing():
    # 5 → 0–10%, 25 → 20–30%, 100 → 90–100%
    bins = _build_histogram([5, 25, 100])
    assert bins[0].count == 1   # 0–10
    assert bins[2].count == 1   # 20–30
    assert bins[9].count == 1   # 90–100


def test_histogram_top_bin_includes_100_pct():
    bins = _build_histogram([100])
    # Only the final bin should pick up 100 — no off-by-one into bin 11.
    assert bins[-1].count == 1
    assert sum(b.count for b in bins) == 1


def test_histogram_lower_inclusive_upper_exclusive():
    # 10 belongs to 10–20 (the second bin), not 0–10.
    bins = _build_histogram([10])
    assert bins[0].count == 0
    assert bins[1].count == 1


# ── auth gating: get_assignment_analytics ─────────────────────────────────────


@pytest.mark.asyncio
async def test_assignment_analytics_404_when_missing():
    db = AsyncMock()
    res = MagicMock()
    res.scalar_one_or_none.return_value = None
    db.execute.return_value = res

    with pytest.raises(HTTPException) as exc:
        await get_assignment_analytics(db, uuid.uuid4(), uuid.uuid4())
    assert exc.value.status_code == 404


@pytest.mark.asyncio
async def test_assignment_analytics_403_when_other_teacher():
    teacher_id = uuid.uuid4()
    other = uuid.uuid4()
    assignment = SimpleNamespace(
        id=uuid.uuid4(),
        teacher_id=other,
        deleted_at=None,
        total_marks=10,
        title="x",
    )

    db = AsyncMock()
    res = MagicMock()
    res.scalar_one_or_none.return_value = assignment
    db.execute.return_value = res

    with pytest.raises(HTTPException) as exc:
        await get_assignment_analytics(db, assignment.id, teacher_id)
    assert exc.value.status_code == 403


# ── auth gating: get_student_progress ─────────────────────────────────────────


@pytest.mark.asyncio
async def test_student_progress_404_when_missing():
    db = AsyncMock()
    res = MagicMock()
    res.scalar_one_or_none.return_value = None
    db.execute.return_value = res

    with pytest.raises(HTTPException) as exc:
        await get_student_progress(db, uuid.uuid4(), uuid.uuid4())
    assert exc.value.status_code == 404


@pytest.mark.asyncio
async def test_student_progress_403_when_other_teacher():
    teacher_id = uuid.uuid4()
    other = uuid.uuid4()
    student = SimpleNamespace(
        id=uuid.uuid4(),
        teacher_id=other,
        name="Jane",
        roll_number="1",
        class_name="10",
        section="A",
    )

    db = AsyncMock()
    res = MagicMock()
    res.scalar_one_or_none.return_value = student
    db.execute.return_value = res

    with pytest.raises(HTTPException) as exc:
        await get_student_progress(db, student.id, teacher_id)
    assert exc.value.status_code == 403


@pytest.mark.asyncio
async def test_student_progress_returns_empty_when_no_submissions():
    teacher_id = uuid.uuid4()
    student = SimpleNamespace(
        id=uuid.uuid4(),
        teacher_id=teacher_id,
        name="Jane",
        roll_number="1",
        class_name="10",
        section="A",
    )

    db = AsyncMock()
    student_result = MagicMock()
    student_result.scalar_one_or_none.return_value = student
    submissions_result = MagicMock()
    submissions_result.scalars.return_value.all.return_value = []
    db.execute.side_effect = [student_result, submissions_result]

    progress = await get_student_progress(db, student.id, teacher_id)
    assert progress.submissions == []
    assert progress.average_score_pct is None
    assert progress.strengths == []
    assert progress.areas_for_improvement == []


def test_default_threshold_is_sane():
    # Sanity: cutoff should be a whole-percent value in [0, 100].
    assert 0 <= DEFAULT_THRESHOLD_PCT <= 100
