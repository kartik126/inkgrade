# Unit tests for the grader module — mocks Gemini's GenerativeModel.
import sys
import types
from unittest.mock import MagicMock

import pytest


# google.api_core may not be installed in the lean test env — provide a stub
# so `app.pipeline.grader` can import its exception types without retries
# actually executing against the real API.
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
    """Tenacity uses time.sleep for backoff — skip it so tests run fast."""
    import tenacity.nap
    monkeypatch.setattr(tenacity.nap, "sleep", lambda _s: None)


from app.pipeline.grader import (  # noqa: E402
    GeminiGrader,
    GradingError,
    GradingOutput,
    MathVerifier,
    QuestionDTO,
    RubricCriterionDTO,
    build_grading_prompt,
)


# ── build_grading_prompt ──────────────────────────────────────────────────────


def _question(num: int = 1, text: str = "What is 2+2?", max_score: int = 4) -> QuestionDTO:
    return QuestionDTO(question_number=num, question_text=text, max_score=max_score)


def _criteria() -> list[RubricCriterionDTO]:
    return [
        RubricCriterionDTO(criterion_text="Correct numerical answer", points=2),
        RubricCriterionDTO(criterion_text="Shows working", points=2, description="any reasoning"),
    ]


def test_prompt_includes_question_rubric_and_answer():
    prompt = build_grading_prompt(_question(), _criteria(), "2+2 = 4")
    assert "What is 2+2?" in prompt
    assert "Correct numerical answer" in prompt
    assert "Shows working" in prompt
    assert "any reasoning" in prompt
    assert "2+2 = 4" in prompt
    assert "valid JSON" in prompt
    assert "no markdown" in prompt.lower()


def test_prompt_handles_empty_answer():
    prompt = build_grading_prompt(_question(), _criteria(), "")
    assert "(empty)" in prompt


def test_prompt_handles_no_criteria():
    prompt = build_grading_prompt(_question(), [], "x")
    assert "no explicit criteria" in prompt


def test_prompt_includes_verification_note_when_provided():
    prompt = build_grading_prompt(_question(), _criteria(), "x = 4", verification_note="is_correct=True; notes=ok")
    assert "Independent verification note" in prompt
    assert "is_correct=True" in prompt


# ── GradingOutput parsing ─────────────────────────────────────────────────────


def test_grading_output_parses_valid_json():
    raw = """{
        "score": 3,
        "max_score": 4,
        "partial_credit_breakdown": [
            {"criterion": "answer", "points_awarded": 2, "points_possible": 2, "reason": "ok"},
            {"criterion": "work", "points_awarded": 1, "points_possible": 2, "reason": "partial"}
        ],
        "feedback": "Nice attempt.",
        "reasoning": "Correct value, partial work shown.",
        "confidence": 0.9,
        "flags": []
    }"""
    out = GradingOutput.model_validate_json(raw)
    assert out.score == 3
    assert len(out.partial_credit_breakdown) == 2
    assert out.partial_credit_breakdown[0].points_awarded == 2


# ── MathVerifier ──────────────────────────────────────────────────────────────


def test_is_stem_subject():
    assert MathVerifier.is_stem_subject("Math") is True
    assert MathVerifier.is_stem_subject("physics") is True
    assert MathVerifier.is_stem_subject("History") is False
    assert MathVerifier.is_stem_subject(None) is False


def test_is_math_answer_detects_equations():
    assert MathVerifier.is_math_answer("x = 5") is True
    assert MathVerifier.is_math_answer("2 + 3") is True
    assert MathVerifier.is_math_answer(r"\frac{1}{2}") is True


def test_is_math_answer_rejects_prose():
    assert MathVerifier.is_math_answer("The mitochondria is the powerhouse") is False
    assert MathVerifier.is_math_answer("") is False


def test_verify_returns_correct_for_equivalent_expressions():
    result = MathVerifier().verify("x = 2 + 3", "5")
    assert result["is_correct"] is True


def test_verify_returns_incorrect_for_wrong_expression():
    result = MathVerifier().verify("x = 2 + 3", "6")
    assert result["is_correct"] is False


def test_verify_handles_missing_expected():
    result = MathVerifier().verify("x = 5", None)
    assert result["is_correct"] is False
    assert "no_expected" in result["notes"]


def test_verify_handles_unparseable_input():
    result = MathVerifier().verify("totally not math !!!", "5")
    assert result["is_correct"] is False


def test_inject_verification_appends_note_before_json_template():
    base = build_grading_prompt(_question(), _criteria(), "x = 5")
    injected = MathVerifier.inject_verification(base, {"is_correct": True, "notes": "matches"})
    assert "Symbolic verifier said" in injected
    # The verifier line must appear BEFORE the JSON template instruction
    assert injected.index("Symbolic verifier said") < injected.index("Return this exact JSON structure")


# ── GeminiGrader ──────────────────────────────────────────────────────────────


def _fake_response(text: str):
    return MagicMock(text=text)


def _valid_json(score: float = 4, conf: float = 0.95, flags: list[str] | None = None) -> str:
    flags = flags or []
    import json
    return json.dumps({
        "score": score,
        "max_score": 4,
        "partial_credit_breakdown": [
            {"criterion": "c1", "points_awarded": score, "points_possible": 4, "reason": "ok"}
        ],
        "feedback": "Good work",
        "reasoning": "All correct",
        "confidence": conf,
        "flags": flags,
    })


def test_grader_returns_validated_output_on_first_call():
    fake_model = MagicMock()
    fake_model.generate_content.return_value = _fake_response(_valid_json())

    grader = GeminiGrader(model=fake_model)
    out = grader.grade_answer(_question(), _criteria(), "2+2=4")

    assert out.score == 4
    assert out.confidence == 0.95
    fake_model.generate_content.assert_called_once()
    # Verify gemini config was set correctly
    _args, kwargs = fake_model.generate_content.call_args
    cfg = kwargs.get("generation_config")
    assert cfg["response_mime_type"] == "application/json"
    assert cfg["temperature"] == 0


def test_grader_retries_once_on_malformed_json_then_succeeds():
    fake_model = MagicMock()
    fake_model.generate_content.side_effect = [
        _fake_response("not json at all {"),
        _fake_response(_valid_json(score=3, conf=0.8)),
    ]
    grader = GeminiGrader(model=fake_model)
    out = grader.grade_answer(_question(), _criteria(), "2+2=4")

    assert out.score == 3
    assert fake_model.generate_content.call_count == 2
    # Stricter prompt should have been used on retry
    second_prompt = fake_model.generate_content.call_args_list[1][0][0]
    assert "previous response was not valid JSON" in second_prompt


def test_grader_raises_after_two_unparseable_responses():
    fake_model = MagicMock()
    fake_model.generate_content.side_effect = [
        _fake_response("garbage"),
        _fake_response("still garbage"),
    ]
    grader = GeminiGrader(model=fake_model)
    with pytest.raises(GradingError, match="unparseable JSON"):
        grader.grade_answer(_question(), _criteria(), "x")


def test_grader_retries_on_google_api_error_then_succeeds():
    from google.api_core.exceptions import GoogleAPIError

    fake_model = MagicMock()
    fake_model.generate_content.side_effect = [
        GoogleAPIError("transient"),
        GoogleAPIError("still transient"),
        _fake_response(_valid_json()),
    ]
    grader = GeminiGrader(model=fake_model)
    out = grader.grade_answer(_question(), _criteria(), "2+2=4")
    assert out.score == 4
    assert fake_model.generate_content.call_count == 3


def test_grader_gives_up_after_max_attempts_on_api_error():
    from google.api_core.exceptions import GoogleAPIError

    fake_model = MagicMock()
    fake_model.generate_content.side_effect = GoogleAPIError("persistent")
    grader = GeminiGrader(model=fake_model)
    with pytest.raises(GoogleAPIError):
        grader.grade_answer(_question(), _criteria(), "x")
    assert fake_model.generate_content.call_count == 3


def test_grader_low_confidence_response_passes_through():
    """The grader doesn't add 'low_confidence' itself — that's the celery
    task's job. But the grader must faithfully return the model's confidence."""
    fake_model = MagicMock()
    fake_model.generate_content.return_value = _fake_response(_valid_json(conf=0.4))
    grader = GeminiGrader(model=fake_model)
    out = grader.grade_answer(_question(), _criteria(), "x")
    assert out.confidence == 0.4
    assert "low_confidence" not in out.flags
