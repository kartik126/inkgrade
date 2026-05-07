# Celery task definitions for the grading pipeline.
# Each task uses a synchronous SQLAlchemy session (not async) — Celery workers are sync.
import structlog
from celery import Task
from sqlalchemy import create_engine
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
    5. Trigger HTR stub (Phase 5)
    """
    # Lazy imports inside task to avoid circular imports at module load time
    from app.models.student import SubmissionPage, Submission, SubmissionStatus
    from app.pipeline.preprocessor import preprocess_pipeline, save_processed_image

    logger.info("task_preprocess_start", page_id=page_id)
    db = _get_db()
    try:
        page = db.get(SubmissionPage, page_id)
        if not page:
            logger.error("task_preprocess_page_not_found", page_id=page_id)
            return {"status": "error", "reason": "page not found"}

        # Run pipeline
        result = preprocess_pipeline(page.original_image_path, num_zones=1)

        # Save processed image
        processed_path = save_processed_image(result.processed_image, page.original_image_path)
        page.processed_image_path = processed_path
        db.commit()

        # Update submission status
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

        # Phase 5: trigger HTR (stub — will be implemented in Phase 5)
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
    queue="pipeline",
)
def run_htr_on_page(self: Task, page_id: str) -> dict:
    """HTR task stub — implemented in Phase 5."""
    logger.info("task_htr_stub", page_id=page_id)
    return {"status": "pending_phase5", "page_id": page_id}


@celery.task(
    bind=True,
    name="app.workers.tasks.grade_submission",
    queue="pipeline",
)
def grade_submission(self: Task, submission_id: str) -> dict:
    """Grading task stub — implemented in Phase 6."""
    logger.info("task_grade_stub", submission_id=submission_id)
    return {"status": "pending_phase6", "submission_id": submission_id}
