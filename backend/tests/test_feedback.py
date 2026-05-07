# Unit tests for the feedback module — mocks Gemini's GenerativeModel.
import json
import sys
import types
from unittest.mock import MagicMock

import pytest


if "google.api_core" not in sys.modules:
    google_pkg = sys.modules.setdefault("google", types.ModuleType("google"))
    api_core = types.ModuleType("google.api_core")
    exceptions_mod = types.ModuleType("google.api_core.exceptions")

    class _GoogleAPIError(Exception):
        pass

    exceptions_mod.GoogleAPIError = _GoogleAPIError
    api_core.exceptions = exceptions_mod
    sys.modules["google.api_core"] = api_core
    sys.modules["google.api_core.exceptions"] = exceptions_mod
    google_pkg.api_core = api_core


@pytest.fixture(autouse=True)
def _no_retry_sleep(monkeypatch):
    import tenacity.nap
    monkeypatch.setattr(tenacity.nap, "sleep", lambda _s: None)


from app.pipeline.feedback import (  # noqa: E402
    ClassInsights,
    FeedbackError,
    GeminiFeedbackGenerator,
    GradingResultDTO,
    QuestionAggregateDTO,
    StudentFeedback,
)


def _result(num: int = 1, score: float = 4, max_score: float = 5, flags: list[str] | None = None) -> GradingResultDTO:
    return GradingResultDTO(
        question_number=num,
        question_text=f"Q{num}",
        score=score,
        max_score=max_score,
        ai_reasoning="reasoning",
        flags=flags or [],
    )


def _agg(num: int = 1, avg: float = 3.0, max_score: float = 5) -> QuestionAggregateDTO:
    return QuestionAggregateDTO(
        question_number=num,
        question_text=f"Q{num}",
        average_score=avg,
        max_score=max_score,
        common_flags=["low_confidence"],
    )


# ── Schemas ───────────────────────────────────────────────────────────────────


def test_student_feedback_schema_validates():
    sf = StudentFeedback.model_validate({
        "strengths": ["clear writing"],
        "areas_for_improvement": ["show working"],
        "overall_comment": "Good attempt overall.",
        "suggested_topics": ["fractions"],
    })
    assert sf.overall_comment.startswith("Good")


def test_class_insights_schema_validates():
    ci = ClassInsights.model_validate({
        "weakest_questions": ["3"],
        "common_errors": ["sign errors"],
        "teaching_gaps": ["fractions"],
        "class_summary": "Class struggled most with Q3.",
    })
    assert ci.weakest_questions == ["3"]


# ── generate_student_feedback ─────────────────────────────────────────────────


def test_student_feedback_calls_gemini_with_correct_config():
    fake_model = MagicMock()
    payload = {
        "strengths": ["a", "b"],
        "areas_for_improvement": ["c"],
        "overall_comment": "Keep going.",
        "suggested_topics": [],
    }
    fake_model.generate_content.return_value = MagicMock(text=json.dumps(payload))

    gen = GeminiFeedbackGenerator(model=fake_model)
    out = gen.generate_student_feedback([_result(1, 4, 5), _result(2, 3, 5)])

    assert out.overall_comment == "Keep going."
    fake_model.generate_content.assert_called_once()
    cfg = fake_model.generate_content.call_args.kwargs["generation_config"]
    assert cfg["response_mime_type"] == "application/json"
    assert cfg["temperature"] == 0


def test_student_feedback_raises_on_empty_input():
    gen = GeminiFeedbackGenerator(model=MagicMock())
    with pytest.raises(FeedbackError):
        gen.generate_student_feedback([])


def test_student_feedback_raises_on_malformed_json():
    fake_model = MagicMock()
    fake_model.generate_content.return_value = MagicMock(text="not json")
    gen = GeminiFeedbackGenerator(model=fake_model)
    with pytest.raises(FeedbackError):
        gen.generate_student_feedback([_result()])


# ── generate_class_insights ───────────────────────────────────────────────────


def test_class_insights_returns_validated_object():
    fake_model = MagicMock()
    payload = {
        "weakest_questions": ["1"],
        "common_errors": ["sign error"],
        "teaching_gaps": ["fractions"],
        "class_summary": "Most students missed Q1.",
    }
    fake_model.generate_content.return_value = MagicMock(text=json.dumps(payload))

    gen = GeminiFeedbackGenerator(model=fake_model)
    out = gen.generate_class_insights([_agg(1, 1.0, 5), _agg(2, 4.5, 5)])

    assert out.weakest_questions == ["1"]
    assert out.class_summary.startswith("Most")


def test_class_insights_raises_on_empty_input():
    gen = GeminiFeedbackGenerator(model=MagicMock())
    with pytest.raises(FeedbackError):
        gen.generate_class_insights([])


# ── retry behaviour ───────────────────────────────────────────────────────────


def test_feedback_retries_on_google_api_error_then_succeeds():
    from google.api_core.exceptions import GoogleAPIError

    fake_model = MagicMock()
    payload = {
        "strengths": [],
        "areas_for_improvement": [],
        "overall_comment": "ok",
        "suggested_topics": [],
    }
    fake_model.generate_content.side_effect = [
        GoogleAPIError("transient"),
        MagicMock(text=json.dumps(payload)),
    ]
    gen = GeminiFeedbackGenerator(model=fake_model)
    out = gen.generate_student_feedback([_result()])
    assert out.overall_comment == "ok"
    assert fake_model.generate_content.call_count == 2
