# AI Grading Assistant — Claude Code Instructions

## Project Overview
An AI-powered dashboard for grading and evaluating handwritten assignments.
Teachers upload scanned/photographed assignment pages → AI transcribes handwriting →
AI grades against teacher-defined rubrics → Dashboard shows insights and analytics.

## Core Problem Being Solved
- Manual grading is time-consuming and inconsistent
- Teachers need scalable, objective grading tools
- Students need faster, structured feedback

---

## Tech Stack (Strict — Do Not Deviate Without Asking)

### Backend
- **Runtime:** Python 3.11+
- **Framework:** FastAPI
- **Task Queue:** Celery + Redis (async grading pipeline)
- **Database:** PostgreSQL with SQLAlchemy ORM (use JSONB for rubric/result schemas)
- **File Storage:** Local filesystem for dev, S3-compatible (MinIO) for production
- **Image Processing:** OpenCV + Pillow
- **HTR (Handwriting Recognition):** Google Vision API (primary), TrOCR as fallback
- **Grading AI:** Google Gemini API (`gemini-2.0-flash`) via `google-generativeai`
- **Math Verification:** SymPy for symbolic math validation
- **Auth:** JWT-based auth with python-jose

### Frontend
- **Framework:** Next.js 14 (App Router)
- **Styling:** Tailwind CSS
- **Components:** shadcn/ui
- **Charts:** Recharts
- **State:** Zustand for client state, React Query for server state
- **Real-time:** Server-Sent Events (SSE) for grading progress updates

### Infrastructure (Dev)
- **Containerization:** Docker + Docker Compose
- **Database:** PostgreSQL 15
- **Cache/Queue:** Redis 7
- **Reverse Proxy:** Nginx (in docker-compose)

---

## Repository Structure

```
grading-ai/
├── CLAUDE.md                    # This file
├── docker-compose.yml
├── .env.example
├── docs/
│   ├── TASK_BREAKDOWN.md        # Phased task list — read before starting
│   └── API_SPEC.md              # API contracts (generated as built)
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI entry point
│   │   ├── config.py            # Settings via pydantic-settings
│   │   ├── database.py          # DB engine + session
│   │   ├── models/              # SQLAlchemy models
│   │   ├── schemas/             # Pydantic request/response schemas
│   │   ├── routers/             # FastAPI route handlers
│   │   ├── services/            # Business logic layer
│   │   ├── pipeline/            # Grading pipeline (image → HTR → grade)
│   │   │   ├── preprocessor.py
│   │   │   ├── htr.py
│   │   │   ├── grader.py
│   │   │   └── feedback.py
│   │   └── workers/             # Celery tasks
│   ├── tests/
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── app/                     # Next.js App Router
│   ├── components/
│   │   ├── ui/                  # shadcn/ui components
│   │   ├── dashboard/
│   │   ├── assignments/
│   │   └── grading/
│   ├── lib/
│   ├── hooks/
│   ├── store/                   # Zustand stores
│   ├── package.json
│   └── Dockerfile
└── nginx/
    └── nginx.conf
```

---

## Coding Rules & Conventions

### General
- Always read `docs/TASK_BREAKDOWN.md` before starting any new phase
- Complete tasks in phase order — do not skip ahead
- Write a brief comment at the top of every new file explaining its purpose
- Every function must have a docstring (Python) or JSDoc comment (JS/TS)
- No hardcoded secrets — all config via environment variables in `.env`
- Commit-ready code only — no debug `print()` or `console.log()` left in

### Backend (Python)
- Use `async/await` throughout FastAPI routes — no blocking I/O on the main thread
- Services layer handles all business logic — routers only parse request/call service
- DB queries via SQLAlchemy ORM only — no raw SQL except for complex analytics
- Always use Pydantic schemas for request validation and response serialization
- Celery tasks must be idempotent — safe to retry on failure
- Use `structlog` for structured JSON logging, never `print()`
- Type hints are mandatory on all function signatures

### Frontend (TypeScript)
- TypeScript strict mode — no `any` types
- Components go in `components/`, pages in `app/`
- Every API call goes through a typed client in `lib/api.ts` — no raw `fetch` in components
- Use React Query for all server data — no `useEffect` + `fetch` patterns
- Forms use React Hook Form + Zod for validation
- Mobile-first responsive design — test at 375px width

### Pipeline Rules (Critical)
- Image preprocessing ALWAYS runs before HTR — never skip it
- Every pipeline step must return a confidence score
- If confidence < 0.7, flag for human review — do not auto-grade low-confidence results
- Log every pipeline step's input/output and latency for debugging
- The Claude grading prompt lives in `backend/app/pipeline/grader.py` — single source of truth

### Database Rules
- Use Alembic for ALL schema changes — never modify tables manually
- Every table needs: `id` (UUID), `created_at`, `updated_at`
- Soft deletes only — add `deleted_at` field, never hard delete grading records
- Index on: `assignment_id`, `student_id`, `teacher_id`, `status`

---

## Environment Variables Required

```bash
# Database
DATABASE_URL=postgresql+asyncpg://user:pass@localhost:5432/grading_ai

# Redis
REDIS_URL=redis://localhost:6379/0

# AI Services
ANTHROPIC_API_KEY=sk-ant-...
GOOGLE_VISION_API_KEY=...

# Storage
STORAGE_BACKEND=local          # local | s3
LOCAL_STORAGE_PATH=./uploads
S3_BUCKET=grading-ai-uploads
S3_ENDPOINT_URL=http://localhost:9000

# Auth
JWT_SECRET_KEY=...
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=60

# App
APP_ENV=development            # development | production
LOG_LEVEL=INFO
```

---

## Key Data Models (Mental Map)

```
Teacher
  └── creates → Assignment (has rubric)
        └── has many → Submission (one per student)
              └── has many → SubmissionPage (one image each)
                    └── has → HTRResult (transcribed text + confidence)
                    └── has → GradingResult (score + feedback + AI reasoning)

Student
  └── has many → Submission
```

---

## Grading Pipeline Flow

```
[Image Upload]
     ↓
[Preprocessor]  → deskew, denoise, enhance contrast, segment zones
     ↓
[HTR Engine]    → transcribe handwriting → confidence score
     ↓ (if confidence >= 0.7)
[Grader]        → Claude API + rubric → score + partial credit + reasoning
     ↓
[Feedback]      → generate student-facing feedback summary
     ↓
[Store Results] → save to DB, update assignment status
     ↓
[Notify]        → SSE push to teacher dashboard
```

---

## Gemini API Grading Prompt Pattern

When calling the Gemini API for grading, always use this structured pattern:

```python
# In grader.py — always follow this pattern
import google.generativeai as genai

model = genai.GenerativeModel("gemini-2.0-flash")

prompt = f"""You are an expert educational grader. Grade the student's answer
against the provided rubric. Return ONLY valid JSON, no markdown, no explanation.

Question: {question_text}
Rubric: {rubric_json}
Student Answer (transcribed): {transcribed_answer}
Max Score: {max_score}

Return this exact JSON structure:
{{
  "score": <number>,
  "max_score": <number>,
  "partial_credit_breakdown": [
    {{ "criterion": "...", "points_awarded": 0, "points_possible": 0, "reason": "..." }}
  ],
  "feedback": "<student-facing feedback, encouraging tone>",
  "reasoning": "<internal reasoning, teacher-visible>",
  "confidence": <0.0-1.0>,
  "flags": []
}}
"""

response = model.generate_content(
    prompt,
    generation_config=genai.GenerationConfig(
        temperature=0,
        response_mime_type="application/json",  # native JSON mode — no fences to strip
    )
)

result = GradingOutput.model_validate_json(response.text)
```

Key Gemini-specific rules:
- Always set `response_mime_type="application/json"` — eliminates markdown fence stripping
- Always set `temperature=0` for grading — determinism matters
- Use `google.api_core.exceptions.GoogleAPIError` for error catching
- Use `tenacity` for retry logic with exponential backoff
- Never call Gemini API from a web request thread — only from Celery workers

---

## What "Done" Looks Like Per Phase

Before marking a phase complete, verify:
- [ ] All endpoints return correct HTTP status codes
- [ ] Error cases handled (not just happy path)
- [ ] Basic test coverage for the service layer
- [ ] Frontend shows loading/error/empty states (not just success)
- [ ] No TypeScript or Python type errors
- [ ] Docker Compose still boots cleanly

---

## Never Do These Things
- Do not store raw API keys in code or committed `.env` files
- Do not auto-grade when pipeline confidence is below 0.7
- Do not hard-delete any grading records
- Do not call Claude API synchronously in a web request — always via Celery worker
- Do not use `SELECT *` in performance-sensitive queries
- Do not use `any` in TypeScript
- Do not block the teacher from overriding any AI grade — override is always possible
