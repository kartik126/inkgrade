# Celery task definitions for the grading pipeline.
# Each task uses a synchronous SQLAlchemy session (not async) — Celery workers are sync.
from decimal import Decimal

import structlog
from celery import Task
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker, Session

from app.config import settings
from app.workers.celery_app import celery

logger = structlog.get_logger()

# Synchronous engine for use inside Celery tasks
_sync_engine = create_engine(
    settings.DATABASE_URL_DIRECT or settings.DATABASE_URL.replace("+asyncpg", "+psycopg2"),
    pool_pre_ping=True,
    pool_size=5,
)
_SyncSession = sessionmaker(bind=_sync_engine)

# HTR confidence threshold: below this, the submission is flagged for human review.
HTR_REVIEW_THRESHOLD = 0.7


def _get_db() -> Session:
    return _SyncSession()


@celery.task(
    bind=True,
    name="app.workers.tasks.preprocess_submission_page",
    max_retries=3,
    default_retry_delay=10,
    queue="pipeline",
)
def preprocess_submission_page(self: Task, page_id: str) -> dict:
    """
    Preprocessing pipeline task.
    1. Load SubmissionPage from DB
    2. Run full preprocess_pipeline()
    3. Save processed image to storage
    4. Update SubmissionPage.processed_image_path in DB
    5. Trigger HTR
    """
    from app.models.student import SubmissionPage, Submission, SubmissionStatus
    from app.pipeline.preprocessor import preprocess_pipeline, save_processed_image

    logger.info("task_preprocess_start", page_id=page_id)
    db = _get_db()
    try:
        page = db.get(SubmissionPage, page_id)
        if not page:
            logger.error("task_preprocess_page_not_found", page_id=page_id)
            return {"status": "error", "reason": "page not found"}

        result = preprocess_pipeline(page.original_image_path, num_zones=1)

        processed_path = save_processed_image(result.processed_image, page.original_image_path)
        page.processed_image_path = processed_path
        db.commit()

        submission = db.get(Submission, str(page.submission_id))
        if submission and submission.status == SubmissionStatus.pending:
            submission.status = SubmissionStatus.processing
            db.commit()

        logger.info(
            "task_preprocess_done",
            page_id=page_id,
            quality=result.quality_score,
            latency_ms=result.latency_ms.get("total"),
        )

        run_htr_on_page.delay(page_id)

        return {
            "status": "ok",
            "page_id": page_id,
            "quality_score": result.quality_score,
            "processed_path": processed_path,
        }

    except Exception as exc:
        logger.error("task_preprocess_error", page_id=page_id, error=str(exc))
        db.rollback()
        raise self.retry(exc=exc)
    finally:
        db.close()


@celery.task(
    bind=True,
    name="app.workers.tasks.run_htr_on_page",
    max_retries=3,
    default_retry_delay=15,
    queue="pipeline",
)
def run_htr_on_page(self: Task, page_id: str) -> dict:
    """
    Handwriting recognition task.
    1. Load SubmissionPage + assignment questions
    2. Re-segment processed image by question count
    3. Run HTRRouter.transcribe()
    4. Save HTRResult records (one per zone, matched to question by order)
    5. If any zone confidence < HTR_REVIEW_THRESHOLD, mark submission review_needed
    6. If all submission pages are transcribed AND no review needed, trigger grading
    """
    from app.models.assignment import Question
    from app.models.htr import HTRResult
    from app.models.student import Submission, SubmissionPage, SubmissionStatus
    from app.pipeline.htr import HTRRouter
    from app.pipeline.preprocessor import load_image, segment_zones

    logger.info("task_htr_start", page_id=page_id)
    db = _get_db()
    try:
        page = db.get(SubmissionPage, page_id)
        if not page:
            logger.error("task_htr_page_not_found", page_id=page_id)
            return {"status": "error", "reason": "page not found"}

        if not page.processed_image_path:
            logger.error("task_htr_no_processed_image", page_id=page_id)
            return {"status": "error", "reason": "page not preprocessed"}

        submission = db.get(Submission, str(page.submission_id))
        if not submission:
            logger.error("task_htr_submission_not_found", page_id=page_id)
            return {"status": "error", "reason": "submission not found"}

        # Look up assignment questions in canonical order to map zones → questions.
        questions = db.execute(
            select(Question)
            .where(Question.assignment_id == submission.assignment_id)
            .order_by(Question.order_index, Question.question_number)
        ).scalars().all()

        # One zone per question for now; if there are no questions, fall back to a single zone.
        num_zones = max(len(questions), 1)
        image = load_image(page.processed_image_path)
        zones = segment_zones(image, num_zones=num_zones)

        router = HTRRouter()
        transcriptions = router.transcribe(zones)

        # Persist results
        any_low_confidence = False
        for t in transcriptions:
            question_id = questions[t.zone_index].id if t.zone_index < len(questions) else None
            db.add(HTRResult(
                page_id=page.id,
                question_id=question_id,
                zone_index=t.zone_index,
                transcribed_text=t.text,
                confidence_score=Decimal(str(round(t.confidence, 3))),
                htr_engine_used=t.engine,
                raw_response_json=t.raw_response,
            ))
            if t.confidence < HTR_REVIEW_THRESHOLD:
                any_low_confidence = True

        if any_low_confidence:
            submission.status = SubmissionStatus.review_needed
        db.commit()

        logger.info(
            "task_htr_done",
            page_id=page_id,
            zones=len(transcriptions),
            min_confidence=min((t.confidence for t in transcriptions), default=0.0),
            review_needed=any_low_confidence,
        )

        # Trigger grading only when every page in the submission has HTR results
        # and the submission is not flagged for review.
        if not any_low_confidence and _all_pages_transcribed(db, submission.id):
            grade_submission.delay(str(submission.id))

        return {
            "status": "ok",
            "page_id": page_id,
            "zone_count": len(transcriptions),
            "review_needed": any_low_confidence,
        }

    except Exception as exc:
        logger.error("task_htr_error", page_id=page_id, error=str(exc))
        db.rollback()
        raise self.retry(exc=exc)
    finally:
        db.close()


def _all_pages_transcribed(db: Session, submission_id) -> bool:
    """True when every page of a submission has at least one HTRResult."""
    from app.models.htr import HTRResult
    from app.models.student import SubmissionPage

    page_ids = db.execute(
        select(SubmissionPage.id).where(SubmissionPage.submission_id == submission_id)
    ).scalars().all()
    if not page_ids:
        return False

    transcribed_page_ids = db.execute(
        select(HTRResult.page_id).where(HTRResult.page_id.in_(page_ids)).distinct()
    ).scalars().all()
    return set(page_ids) == set(transcribed_page_ids)


# ── Phase 6: grading task ─────────────────────────────────────────────────────

# A grading result with confidence below this is flagged "low_confidence" and
# the parent submission is marked review_needed.
GRADING_REVIEW_THRESHOLD = 0.7

# Channel name for SSE pub-sub events; consumed by the teacher dashboard endpoint.
SSE_GRADING_CHANNEL = "sse:grading_events"


@celery.task(
    bind=True,
    name="app.workers.tasks.grade_submission",
    queue="pipeline",
    autoretry_for=(Exception,),
    retry_backoff=True,
    max_retries=3,
)
def grade_submission(self: Task, submission_id: str) -> dict:
    """
    Run AI grading for one submission.
    1. Load HTRResult records, assignment + questions + rubric criteria
    2. For each question: optional MathVerifier → GeminiGrader.grade_answer
    3. Persist GradingResult rows
    4. Generate + persist StudentFeedback
    5. Update submission total_score/status/graded_at
    6. Publish SSE event so the teacher dashboard updates live
    """
    from datetime import datetime, timezone

    from sqlalchemy.orm import selectinload

    from app.models.assignment import Assignment, Question, RubricCriterion
    from app.models.grading import GradingResult, StudentFeedback as StudentFeedbackRow
    from app.models.htr import HTRResult
    from app.models.student import Submission, SubmissionPage, SubmissionStatus
    from app.pipeline.feedback import (
        GeminiFeedbackGenerator,
        GradingResultDTO,
    )
    from app.pipeline.grader import (
        GeminiGrader,
        MathVerifier,
        QuestionDTO,
        RubricCriterionDTO,
    )

    logger.info("task_grade_start", submission_id=submission_id, attempt=self.request.retries + 1)
    db = _get_db()
    try:
        submission = db.get(Submission, submission_id)
        if not submission:
            logger.error("task_grade_submission_not_found", submission_id=submission_id)
            return {"status": "error", "reason": "submission not found"}

        assignment = db.get(Assignment, str(submission.assignment_id))
        if not assignment:
            logger.error("task_grade_assignment_not_found", submission_id=submission_id)
            return {"status": "error", "reason": "assignment not found"}

        questions = db.execute(
            select(Question)
            .where(Question.assignment_id == assignment.id)
            .order_by(Question.order_index, Question.question_number)
            .options(selectinload(Question.criteria))
        ).scalars().all()
        if not questions:
            logger.warning("task_grade_no_questions", submission_id=submission_id)
            return {"status": "error", "reason": "assignment has no questions"}

        # Map question_id → latest HTRResult for this submission's pages
        page_ids = db.execute(
            select(SubmissionPage.id).where(SubmissionPage.submission_id == submission.id)
        ).scalars().all()
        htr_rows = db.execute(
            select(HTRResult)
            .where(HTRResult.page_id.in_(page_ids))
            .order_by(HTRResult.created_at.desc())
        ).scalars().all()
        htr_by_question: dict = {}
        for row in htr_rows:
            if row.question_id and row.question_id not in htr_by_question:
                htr_by_question[row.question_id] = row

        grader = GeminiGrader()
        verifier = MathVerifier()
        is_stem = MathVerifier.is_stem_subject(assignment.subject)

        result_rows: list[GradingResult] = []
        feedback_dtos: list[GradingResultDTO] = []
        any_flagged = False

        for q in questions:
            htr_row = htr_by_question.get(q.id)
            transcribed = htr_row.transcribed_text if htr_row else ""

            verification_note: str | None = None
            if is_stem and verifier.is_math_answer(transcribed):
                vresult = verifier.verify(transcribed, expected_approach=None)
                verification_note = (
                    f"is_correct={vresult['is_correct']}; notes={vresult['notes']}"
                )

            criteria_dtos = [
                RubricCriterionDTO(
                    criterion_text=c.criterion_text,
                    points=c.points,
                    description=c.description,
                )
                for c in q.criteria
            ]
            question_dto = QuestionDTO(
                question_number=q.question_number,
                question_text=q.question_text,
                max_score=q.max_score,
            )

            output = grader.grade_answer(
                question_dto, criteria_dtos, transcribed, verification_note=verification_note
            )

            flags = list(output.flags)
            if output.confidence < GRADING_REVIEW_THRESHOLD and "low_confidence" not in flags:
                flags.append("low_confidence")
            if flags:
                any_flagged = True

            row = GradingResult(
                submission_id=submission.id,
                question_id=q.id,
                htr_result_id=htr_row.id if htr_row else None,
                score=Decimal(str(round(output.score, 2))),
                max_score=Decimal(str(round(output.max_score, 2))),
                partial_credit_json=[c.model_dump() for c in output.partial_credit_breakdown],
                ai_feedback=output.feedback,
                ai_reasoning=output.reasoning,
                confidence=Decimal(str(round(output.confidence, 3))),
                flags=flags,
                ai_provider=GeminiGrader.PROVIDER,
            )
            result_rows.append(row)
            feedback_dtos.append(GradingResultDTO(
                question_number=q.question_number,
                question_text=q.question_text,
                score=output.score,
                max_score=output.max_score,
                ai_reasoning=output.reasoning,
                flags=flags,
            ))

        db.add_all(result_rows)
        db.flush()  # assign IDs without committing yet

        feedback_generator = GeminiFeedbackGenerator()
        student_feedback = feedback_generator.generate_student_feedback(feedback_dtos)
        db.add(StudentFeedbackRow(
            submission_id=submission.id,
            strengths=student_feedback.strengths,
            areas_for_improvement=student_feedback.areas_for_improvement,
            overall_comment=student_feedback.overall_comment,
            suggested_topics=student_feedback.suggested_topics,
            ai_provider=GeminiFeedbackGenerator.PROVIDER,
        ))

        total_score = sum((float(r.score) for r in result_rows), 0.0)
        submission.total_score = Decimal(str(round(total_score, 2)))
        submission.graded_at = datetime.now(timezone.utc)
        submission.status = (
            SubmissionStatus.review_needed if any_flagged else SubmissionStatus.graded
        )
        db.commit()

        _publish_sse_event({
            "submission_id": str(submission.id),
            "assignment_id": str(submission.assignment_id),
            "status": submission.status.value,
            "total_score": float(submission.total_score),
        })

        logger.info(
            "task_grade_done",
            submission_id=submission_id,
            total_score=float(submission.total_score),
            status=submission.status.value,
            review_needed=any_flagged,
        )
        return {
            "status": "ok",
            "submission_id": submission_id,
            "total_score": float(submission.total_score),
            "submission_status": submission.status.value,
        }

    except Exception as exc:
        logger.error("task_grade_error", submission_id=submission_id, error=str(exc))
        db.rollback()
        raise


def _publish_sse_event(payload: dict) -> None:
    """Publish a grading-completed event to the SSE pub-sub channel.

    Best-effort: if Redis is unreachable we log and continue rather than
    failing the whole grading task — the data is already persisted.
    """
    import json as _json

    try:
        import redis  # lazy import — keeps tests free of redis dependency

        client = redis.Redis.from_url(settings.REDIS_URL)
        client.publish(SSE_GRADING_CHANNEL, _json.dumps(payload))
    except Exception as exc:  # noqa: BLE001
        logger.warning("sse_publish_failed", error=str(exc), payload=payload)
