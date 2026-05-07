"""Re-queue HTR tasks for submissions stuck in 'processing' state."""
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))

from sqlalchemy import create_engine, select, text
from sqlalchemy.orm import sessionmaker

from app.config import settings

engine = create_engine(
    settings.DATABASE_URL_DIRECT or settings.DATABASE_URL.replace("+asyncpg", "+psycopg2"),
    pool_pre_ping=True,
)
Session = sessionmaker(bind=engine)
db = Session()

from app.models.student import Submission, SubmissionPage, SubmissionStatus
from app.workers.tasks import run_htr_on_page

stuck = db.execute(
    select(Submission).where(Submission.status == SubmissionStatus.processing)
).scalars().all()

print(f"Found {len(stuck)} stuck submission(s)")

for sub in stuck:
    pages = db.execute(
        select(SubmissionPage).where(SubmissionPage.submission_id == sub.id)
    ).scalars().all()
    print(f"  Submission {sub.id}: re-queuing {len(pages)} page(s)")
    for page in pages:
        run_htr_on_page.delay(str(page.id))

db.close()
print("Done — check Celery logs for progress.")
