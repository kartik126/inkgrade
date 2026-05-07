# Celery application instance — configured from settings, used by all tasks.
from celery import Celery
from app.config import settings

celery = Celery(
    "gradeai",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
    include=["app.workers.tasks"],
)

celery.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_acks_late=True,          # ack only after task completes — safe to retry on crash
    worker_prefetch_multiplier=1, # one task at a time per worker process
    task_routes={
        "app.workers.tasks.preprocess_submission_page": {"queue": "pipeline"},
        "app.workers.tasks.run_htr_on_page": {"queue": "pipeline"},
        "app.workers.tasks.grade_submission": {"queue": "pipeline"},
    },
)
