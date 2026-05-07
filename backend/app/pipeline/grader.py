# AI grader — Gemini-backed scoring of a transcribed answer against a rubric.
# Lives downstream of HTR in the pipeline; called per-question from grade_submission.
import json
import re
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


class CriterionResult(BaseModel):
    """One rubric criterion's contribution to the overall score."""
    criterion: str
    points_awarded: float
    points_possible: float
    reason: str


class GradingOutput(BaseModel):
    """Validated structured grading output returned by Gemini."""
    score: float
    max_score: float
    partial_credit_breakdown: list[CriterionResult] = Field(default_factory=list)
    feedback: str
    reasoning: str
    confidence: float
    flags: list[str] = Field(default_factory=list)


@dataclass
class RubricCriterionDTO:
    """Plain-data view of a RubricCriterion to keep this module ORM-agnostic."""
    criterion_text: str
    points: int
    description: str | None = None


@dataclass
class QuestionDTO:
    """Plain-data view of a Question for prompt building."""
    question_number: int
    question_text: str
    max_score: int


# ── Errors ────────────────────────────────────────────────────────────────────


class GradingError(Exception):
    """Raised when grading fails non-recoverably (after all retries)."""


# ── Prompt builder ────────────────────────────────────────────────────────────


_PROMPT_TEMPLATE = """You are an expert educational grader. Grade the student's
answer against the provided rubric. Return ONLY valid JSON, no markdown fences,
no commentary, no leading or trailing text.

Question {question_number}: {question_text}
Max Score: {max_score}

Rubric:
{rubric_lines}

Student Answer (transcribed from handwriting — may contain OCR artefacts):
\"\"\"
{transcribed_answer}
\"\"\"
{verification_section}
Award partial credit per criterion. Your `score` MUST equal the sum of
`points_awarded` across `partial_credit_breakdown`. The student-facing
`feedback` should be encouraging but honest; `reasoning` is internal.
Set `confidence` low (< 0.7) if the transcription is unintelligible, the
answer is off-topic, or you are unsure. Use `flags` to surface issues
(e.g. "illegible_section", "off_topic", "math_inconsistent").

Return this exact JSON structure:
{{
  "score": <number>,
  "max_score": {max_score},
  "partial_credit_breakdown": [
    {{ "criterion": "...", "points_awarded": 0, "points_possible": 0, "reason": "..." }}
  ],
  "feedback": "<student-facing>",
  "reasoning": "<internal, teacher-visible>",
  "confidence": <0.0-1.0>,
  "flags": []
}}
"""


def build_grading_prompt(
    question: QuestionDTO,
    rubric_criteria: list[RubricCriterionDTO],
    transcribed_answer: str,
    verification_note: str | None = None,
) -> str:
    """Compose the single-prompt grading instruction sent to Gemini.

    `verification_note`, when provided, is appended as a bullet for the model
    to consider — produced by `MathVerifier.inject_verification`.
    """
    if rubric_criteria:
        rubric_lines = "\n".join(
            f"- ({c.points} pts) {c.criterion_text}"
            + (f" — {c.description}" if c.description else "")
            for c in rubric_criteria
        )
    else:
        rubric_lines = "- (no explicit criteria — grade holistically against question intent)"

    verification_section = ""
    if verification_note:
        verification_section = (
            "\nIndependent verification note (use as input to your judgement, "
            f"not as ground truth):\n{verification_note}\n"
        )

    return _PROMPT_TEMPLATE.format(
        question_number=question.question_number,
        question_text=question.question_text,
        max_score=question.max_score,
        rubric_lines=rubric_lines,
        transcribed_answer=transcribed_answer or "(empty)",
        verification_section=verification_section,
    )


# ── Math verifier ─────────────────────────────────────────────────────────────


class MathVerifier:
    """Lightweight symbolic-math sanity check for STEM answers.

    Detects whether a transcribed answer looks math-y, and if so attempts to
    compare its evaluated form against an `expected_approach` (a numeric value
    or symbolic expression). Used to enrich the grading prompt with an
    independent signal — never as a hard pass/fail.
    """

    # Equation-ish characters: equals, operators, digits with operators, LaTeX hints.
    _MATH_HINT_RE = re.compile(r"(=|\\frac|\\sqrt|\^|\\int|\\sum|\d\s*[+\-*/]\s*\d)")
    _STEM_SUBJECTS = {"math", "mathematics", "science", "physics", "chemistry"}

    @classmethod
    def is_stem_subject(cls, subject: str | None) -> bool:
        if not subject:
            return False
        return subject.strip().lower() in cls._STEM_SUBJECTS

    @classmethod
    def is_math_answer(cls, text: str) -> bool:
        """True if the transcribed text shows hallmarks of a math expression."""
        if not text:
            return False
        return bool(cls._MATH_HINT_RE.search(text))

    def verify(self, transcribed_text: str, expected_approach: str | None) -> dict:
        """Compare student's expression to an expected one using SymPy.

        Returns `{is_correct, notes}`. Failures (parse errors, no expected
        value, non-math answer) return `is_correct=False` with a note — never
        raise, since this is advisory.
        """
        if not transcribed_text or not expected_approach:
            return {"is_correct": False, "notes": "no_expected_or_empty_answer"}

        # Lazy import — sympy is only needed when we actually verify.
        try:
            from sympy import simplify
            from sympy.parsing.sympy_parser import parse_expr
        except Exception as exc:  # pragma: no cover — sympy is in requirements
            return {"is_correct": False, "notes": f"sympy_unavailable: {exc}"}

        student_clean = self._extract_final_expression(transcribed_text)
        try:
            student_expr = parse_expr(student_clean, evaluate=True)
            expected_expr = parse_expr(expected_approach, evaluate=True)
        except Exception as exc:
            return {"is_correct": False, "notes": f"parse_error: {exc}"}

        try:
            equivalent = simplify(student_expr - expected_expr) == 0
        except Exception as exc:
            return {"is_correct": False, "notes": f"simplify_error: {exc}"}

        return {
            "is_correct": bool(equivalent),
            "notes": (
                f"student={student_expr}; expected={expected_expr}; "
                f"equivalent={equivalent}"
            ),
        }

    @staticmethod
    def _extract_final_expression(text: str) -> str:
        # Take the right-hand side of the last `=` if present — handles "x = 2 + 3 = 5".
        if "=" in text:
            return text.rsplit("=", 1)[-1].strip()
        return text.strip()

    @staticmethod
    def inject_verification(prompt: str, verification_result: dict) -> str:
        """Append the verifier note inside an existing prompt body."""
        note = (
            f"is_correct={verification_result.get('is_correct')}; "
            f"notes={verification_result.get('notes')}"
        )
        # Insert before the JSON template block so the model still sees it.
        return prompt.replace(
            "Return this exact JSON structure:",
            f"Symbolic verifier said: {note}\n\nReturn this exact JSON structure:",
            1,
        )


# ── Gemini grader ─────────────────────────────────────────────────────────────


class GeminiGrader:
    """Thin wrapper around `gemini-2.5-flash` with retries + JSON validation.

    All Gemini calls happen inside Celery workers — never on the request path.
    Honors `temperature=0` for determinism and `response_mime_type=application/json`
    for native structured output.
    """

    MODEL_NAME = "gemini-2.5-flash"
    MAX_ATTEMPTS = 3
    PROVIDER = "gemini"

    def __init__(self, model=None):
        if model is None:
            import google.generativeai as genai  # lazy import
            if not settings.GEMINI_API_KEY:
                raise GradingError("GEMINI_API_KEY is not configured")
            genai.configure(api_key=settings.GEMINI_API_KEY)
            self._model = genai.GenerativeModel(self.MODEL_NAME)
            self._genai = genai
        else:
            self._model = model
            self._genai = None  # tests inject a fake model

    def grade_answer(
        self,
        question: QuestionDTO,
        rubric_criteria: list[RubricCriterionDTO],
        transcribed_text: str,
        verification_note: str | None = None,
    ) -> GradingOutput:
        """Grade one answer; returns a validated `GradingOutput`.

        Retries transient API errors with exponential backoff. On a JSON parse
        failure, retries once with a strictness reminder appended; if that also
        fails, raises `GradingError` so the calling task can flag the
        submission for human review.
        """
        prompt = build_grading_prompt(
            question, rubric_criteria, transcribed_text, verification_note=verification_note
        )

        raw_text = self._call_with_retry(prompt)
        try:
            return GradingOutput.model_validate_json(raw_text)
        except (ValidationError, ValueError, json.JSONDecodeError) as exc:
            logger.warning(
                "grader_json_parse_failed_retrying",
                question_number=question.question_number,
                error=str(exc),
                raw=raw_text[:500],
            )
            stricter = (
                prompt
                + "\n\nIMPORTANT: Your previous response was not valid JSON. "
                "Return ONLY the JSON object, with no prose, no markdown fences."
            )
            raw_text2 = self._call_with_retry(stricter)
            try:
                return GradingOutput.model_validate_json(raw_text2)
            except (ValidationError, ValueError, json.JSONDecodeError) as exc2:
                logger.error(
                    "grader_json_parse_failed_final",
                    question_number=question.question_number,
                    error=str(exc2),
                    raw=raw_text2[:500],
                )
                raise GradingError(
                    f"Gemini returned unparseable JSON twice: {exc2}"
                ) from exc2

    def _call_with_retry(self, prompt: str) -> str:
        """Call Gemini with exponential backoff on transient API errors."""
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
        if last_text is None:  # pragma: no cover — tenacity always sets one or raises
            raise GradingError("Gemini returned no text")
        return last_text
