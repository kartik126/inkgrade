# Feedback synthesizer — turns per-question grades into student-facing
# bullet-point feedback and class-level teaching insights via Gemini.
import json
from dataclasses import dataclass

import structlog
from pydantic import BaseModel, Field, ValidationError
from tenacity import (
    Retrying,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from app.config import settings

logger = structlog.get_logger()


# ── Output schemas ────────────────────────────────────────────────────────────


class StudentFeedback(BaseModel):
    """Submission-level feedback shown to the student."""
    strengths: list[str] = Field(default_factory=list, max_length=3)
    areas_for_improvement: list[str] = Field(default_factory=list, max_length=3)
    overall_comment: str
    suggested_topics: list[str] = Field(default_factory=list)


class ClassInsights(BaseModel):
    """Teacher-facing aggregate insights for one assignment."""
    weakest_questions: list[str] = Field(default_factory=list)
    common_errors: list[str] = Field(default_factory=list)
    teaching_gaps: list[str] = Field(default_factory=list)
    class_summary: str


# ── Inputs (ORM-agnostic DTOs) ────────────────────────────────────────────────


@dataclass
class GradingResultDTO:
    """One graded question's data, fed to feedback synthesis."""
    question_number: int
    question_text: str
    score: float
    max_score: float
    ai_reasoning: str
    flags: list[str]


@dataclass
class QuestionAggregateDTO:
    """Per-question class-level aggregate for ClassInsights."""
    question_number: int
    question_text: str
    average_score: float
    max_score: float
    common_flags: list[str]


# ── Errors ────────────────────────────────────────────────────────────────────


class FeedbackError(Exception):
    """Raised when feedback synthesis fails after retries."""


# ── Generator ─────────────────────────────────────────────────────────────────


_STUDENT_PROMPT = """You are a supportive teacher writing personalised feedback
for a student based on AI-graded responses. Return ONLY valid JSON, no markdown
fences, no prose outside the JSON.

Per-question results:
{question_block}

Total: {total_score} / {total_max}

Write feedback that is concrete, kind, and actionable. Focus on patterns across
questions, not individual mistakes. Keep `strengths` and `areas_for_improvement`
to at most 3 bullet points each. `overall_comment` should be 2–3 sentences.

Return this JSON structure:
{{
  "strengths": ["..."],
  "areas_for_improvement": ["..."],
  "overall_comment": "...",
  "suggested_topics": ["..."]
}}
"""

_CLASS_PROMPT = """You are advising a teacher on what their class struggled with
on a recent assignment. Return ONLY valid JSON, no markdown fences.

Per-question class aggregates:
{question_block}

Identify the weakest questions, recurring error patterns based on common flags,
and topics the teacher should reinforce. Keep `class_summary` to one short
paragraph (3–5 sentences).

Return this JSON structure:
{{
  "weakest_questions": ["question_number or label"],
  "common_errors": ["..."],
  "teaching_gaps": ["..."],
  "class_summary": "..."
}}
"""


class GeminiFeedbackGenerator:
    """Generates `StudentFeedback` and `ClassInsights` via Gemini.

    Mirrors `GeminiGrader`'s call pattern: native JSON mode, temperature=0,
    exponential backoff on transient API errors. Used only inside Celery
    workers.
    """

    MODEL_NAME = "gemini-2.5-flash"
    MAX_ATTEMPTS = 3
    PROVIDER = "gemini"

    def __init__(self, model=None):
        if model is None:
            import google.generativeai as genai  # lazy import
            if not settings.GEMINI_API_KEY:
                raise FeedbackError("GEMINI_API_KEY is not configured")
            genai.configure(api_key=settings.GEMINI_API_KEY)
            self._model = genai.GenerativeModel(self.MODEL_NAME)
        else:
            self._model = model

    def generate_student_feedback(self, results: list[GradingResultDTO]) -> StudentFeedback:
        """Build a `StudentFeedback` from per-question results for one submission."""
        if not results:
            raise FeedbackError("No grading results provided for student feedback")

        question_block = "\n".join(
            f"Q{r.question_number} ({r.score}/{r.max_score}): {r.question_text}\n"
            f"  reasoning: {r.ai_reasoning}\n"
            f"  flags: {r.flags}"
            for r in results
        )
        total_score = sum(r.score for r in results)
        total_max = sum(r.max_score for r in results)

        prompt = _STUDENT_PROMPT.format(
            question_block=question_block,
            total_score=total_score,
            total_max=total_max,
        )
        raw = self._call_with_retry(prompt)
        return self._parse(raw, StudentFeedback)

    def generate_class_insights(self, aggregates: list[QuestionAggregateDTO]) -> ClassInsights:
        """Build a `ClassInsights` from per-question aggregates for one assignment."""
        if not aggregates:
            raise FeedbackError("No aggregates provided for class insights")

        question_block = "\n".join(
            f"Q{a.question_number}: avg {a.average_score:.2f}/{a.max_score} — "
            f"{a.question_text}\n  common_flags: {a.common_flags}"
            for a in aggregates
        )
        prompt = _CLASS_PROMPT.format(question_block=question_block)
        raw = self._call_with_retry(prompt)
        return self._parse(raw, ClassInsights)

    def _parse(self, raw: str, model_cls: type[BaseModel]) -> BaseModel:
        try:
            return model_cls.model_validate_json(raw)
        except (ValidationError, ValueError, json.JSONDecodeError) as exc:
            logger.error(
                "feedback_json_parse_failed",
                model=model_cls.__name__,
                error=str(exc),
                raw=raw[:500],
            )
            raise FeedbackError(f"Gemini returned unparseable JSON: {exc}") from exc

    def _call_with_retry(self, prompt: str) -> str:
        from google.api_core import exceptions as google_exc  # lazy import

        last_text: str | None = None
        for attempt in Retrying(
            stop=stop_after_attempt(self.MAX_ATTEMPTS),
            wait=wait_exponential(multiplier=1, min=1, max=8),
            retry=retry_if_exception_type(google_exc.GoogleAPIError),
            reraise=True,
        ):
            with attempt:
                response = self._model.generate_content(
                    prompt,
                    generation_config={
                        "temperature": 0,
                        "response_mime_type": "application/json",
                    },
                )
                last_text = response.text
        if last_text is None:  # pragma: no cover
            raise FeedbackError("Gemini returned no text")
        return last_text
