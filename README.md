# GradeAI — AI-Powered Handwriting Grading Assistant

An AI-powered dashboard that transforms manual grading of handwritten assignments into a fast, consistent, and scalable evaluation system.

## What It Does
- Teachers upload photos/scans of handwritten assignments
- AI preprocesses images, recognizes handwriting, and grades against teacher-defined rubrics
- Dashboard shows per-student results, class-level insights, and flags uncertain grades for review
- Students can view their grades and personalized feedback

## Tech Stack
| Layer | Technology |
|---|---|
| Backend | Python 3.11 + FastAPI |
| AI Grading | Anthropic Claude API |
| Handwriting OCR | Google Vision API |
| Image Processing | OpenCV + Pillow |
| Task Queue | Celery + Redis |
| Database | PostgreSQL 15 |
| Frontend | Next.js 14 + Tailwind + shadcn/ui |
| Charts | Recharts |
| Storage | MinIO (dev) / S3 (prod) |

## Local Development Setup

### Prerequisites
- Docker Desktop
- Python 3.11+
- Node.js 20+
- API keys: Anthropic, Google Vision

### 1. Clone and configure
```bash
git clone <repo>
cd grading-ai
cp .env.example .env
# Edit .env and fill in your API keys
```

### 2. Start all services
```bash
docker compose up -d
```

### 3. Run database migrations
```bash
docker compose exec backend alembic upgrade head
```

### 4. Access the app
- Frontend: http://localhost:3000
- Backend API: http://localhost:8000
- API Docs (Swagger): http://localhost:8000/docs
- MinIO Console: http://localhost:9001

## Project Structure
See `CLAUDE.md` for full structure and architecture decisions.

## Building It
See `docs/TASK_BREAKDOWN.md` for the phased implementation plan.

## Key Design Decisions
- **Pipeline is async** — grading never blocks the web request, runs via Celery
- **Confidence-gated** — HTR results below 0.7 confidence are always flagged for human review
- **Teacher override always wins** — AI grade is a starting point, teacher can always correct
- **Data flywheel** — every override is logged and feeds back to improve grading models
