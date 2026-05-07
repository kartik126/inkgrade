# Project Task Breakdown — AI Grading Assistant

> **Claude Code Instructions:** Work through phases in strict order.
> Do not begin Phase N+1 until all tasks in Phase N are marked complete.
> After completing each task, add ✅ next to it.

---

## Phase 0 — Project Scaffolding & Infrastructure
*Goal: A running skeleton with all services connected. No features yet.*

### 0.1 Repository & Environment Setup
- [ ] Create monorepo folder structure as defined in `CLAUDE.md`
- [ ] Create `.env.example` with all required keys (no real values)
- [ ] Create `.gitignore` (Python, Node, .env, uploads/)
- [ ] Create root `README.md` with project overview and local setup instructions

### 0.2 Docker Compose Setup
- [ ] `docker-compose.yml` with services: `postgres`, `redis`, `backend`, `frontend`, `nginx`, `minio` (S3-compatible local storage)
- [ ] Nginx config routing `/api/*` → backend, `/*` → frontend
- [ ] Health checks on all services
- [ ] Persistent volumes for postgres data and minio storage
- [ ] Verify: `docker compose up` boots all services without errors

### 0.3 Backend Skeleton
- [ ] `backend/requirements.txt` with all dependencies pinned
- [ ] `backend/app/main.py` — FastAPI app with `/health` endpoint
- [ ] `backend/app/config.py` — pydantic-settings loading all env vars
- [ ] `backend/app/database.py` — async SQLAlchemy engine + session factory
- [ ] `backend/Dockerfile`
- [ ] Alembic initialized (`alembic init alembic/`)
- [ ] Verify: backend starts, `/health` returns `{"status": "ok"}`

### 0.4 Frontend Skeleton
- [ ] Next.js 14 app initialized with TypeScript, Tailwind, App Router
- [ ] shadcn/ui initialized
- [ ] `lib/api.ts` — base Axios/fetch client pointing to backend
- [ ] Basic layout with sidebar placeholder
- [ ] `frontend/Dockerfile`
- [ ] Verify: frontend starts, shows placeholder homepage

---

## Phase 1 — Auth & User Management
*Goal: Teachers can register, log in, and get a JWT. Role system established.*

### 1.1 Database Models
- [ ] `User` model: `id`, `email`, `hashed_password`, `full_name`, `role` (teacher/admin), `created_at`, `updated_at`, `deleted_at`
- [ ] Alembic migration for `users` table
- [ ] Verify migration runs cleanly

### 1.2 Backend Auth
- [ ] Password hashing with `bcrypt`
- [ ] `POST /api/auth/register` — create teacher account
- [ ] `POST /api/auth/login` — returns `access_token` (JWT)
- [ ] `GET /api/auth/me` — returns current user (requires auth)
- [ ] Auth middleware / dependency for protected routes
- [ ] Unit tests: register, login, invalid password, duplicate email

### 1.3 Frontend Auth
- [ ] Login page (`/login`) with email + password form
- [ ] Register page (`/register`)
- [ ] JWT stored in httpOnly cookie (not localStorage)
- [ ] Auth context / Zustand store holding current user
- [ ] Protected route wrapper — redirects to `/login` if unauthenticated
- [ ] Logout functionality
- [ ] Verify: full login → dashboard redirect flow works

---

## Phase 2 — Assignment & Rubric Management
*Goal: Teachers can create assignments with rubrics. Core domain model in place.*

### 2.1 Database Models
- [ ] `Assignment` model: `id`, `teacher_id`, `title`, `subject`, `description`, `total_marks`, `status` (draft/active/closed), `created_at`, `updated_at`, `deleted_at`
- [ ] `Question` model: `id`, `assignment_id`, `question_number`, `question_text`, `max_score`, `order_index`
- [ ] `RubricCriterion` model: `id`, `question_id`, `criterion_text`, `points`, `description`
- [ ] Alembic migrations for all three tables
- [ ] Seed script: create one sample assignment with questions and rubric

### 2.2 Backend — Assignment API
- [ ] `POST /api/assignments` — create assignment (teacher only)
- [ ] `GET /api/assignments` — list teacher's assignments (paginated)
- [ ] `GET /api/assignments/{id}` — get assignment with questions + rubric
- [ ] `PUT /api/assignments/{id}` — update assignment (only if status=draft)
- [ ] `DELETE /api/assignments/{id}` — soft delete
- [ ] `POST /api/assignments/{id}/publish` — change status draft → active

### 2.3 Backend — Question & Rubric API
- [ ] `POST /api/assignments/{id}/questions` — add question with rubric criteria
- [ ] `PUT /api/questions/{id}` — update question
- [ ] `DELETE /api/questions/{id}` — remove question (only in draft)
- [ ] Validation: total of question max_scores must equal assignment total_marks

### 2.4 Frontend — Assignment Management
- [ ] Assignments list page (`/assignments`) with status badges
- [ ] Create assignment form — title, subject, description, total marks
- [ ] Question builder UI — add/edit/reorder questions
- [ ] Rubric builder per question — add criteria with point values
- [ ] Points tally validation (UI shows error if criteria don't add up)
- [ ] Publish assignment button with confirmation dialog
- [ ] Verify: end-to-end create + publish flow

---

## Phase 3 — Student & Submission Management
*Goal: Teacher can add students and submissions can be tracked.*

### 3.1 Database Models
- [ ] `Student` model: `id`, `teacher_id`, `name`, `roll_number`, `class_name`, `section`, `created_at`, `updated_at`
- [ ] `Submission` model: `id`, `assignment_id`, `student_id`, `status` (pending/processing/graded/review_needed), `total_score`, `submitted_at`, `graded_at`
- [ ] `SubmissionPage` model: `id`, `submission_id`, `page_number`, `original_image_path`, `processed_image_path`, `storage_key`
- [ ] Alembic migrations

### 3.2 Backend — Student API
- [ ] `POST /api/students` — add student
- [ ] `GET /api/students` — list students (filterable by class/section)
- [ ] `PUT /api/students/{id}` — update student info
- [ ] `POST /api/students/bulk` — bulk import students via CSV upload

### 3.3 Backend — Submission Upload API
- [ ] `POST /api/assignments/{id}/submissions` — create submission record for a student
- [ ] `POST /api/submissions/{id}/pages` — upload one image page (multipart/form-data)
  - Accepts: JPEG, PNG, HEIC, PDF (single page)
  - Max size: 20MB per page
  - Stores original file to storage backend
  - Returns `page_id` and upload confirmation
- [ ] `GET /api/submissions/{id}` — get submission with pages and grading status
- [ ] `GET /api/assignments/{id}/submissions` — list all submissions for an assignment

### 3.4 Frontend — Submission Upload
- [ ] Student list page with add/bulk import
- [ ] Assignment detail page showing submission status per student
- [ ] Upload UI — drag and drop or file picker, supports multi-page
- [ ] Upload progress indicator per page
- [ ] Submission status tracker (pending → processing → graded)
- [ ] Verify: upload a real image and see it stored correctly

---

## Phase 4 — Image Processing Pipeline
*Goal: Uploaded images are preprocessed and ready for HTR. This is the pipeline foundation.*

### 4.1 Celery Worker Setup
- [ ] `backend/app/workers/celery_app.py` — Celery app config pointing to Redis
- [ ] `backend/app/workers/tasks.py` — task definitions (empty stubs for now)
- [ ] Worker starts correctly alongside the app in docker-compose
- [ ] Test: manually trigger a dummy task and verify it executes

### 4.2 Preprocessor Module
*File: `backend/app/pipeline/preprocessor.py`*
- [ ] `load_image(path)` — load image from local/S3 storage into numpy array
- [ ] `deskew(image)` — detect and correct tilt using Hough transform (OpenCV)
- [ ] `denoise(image)` — remove noise while preserving handwriting strokes
- [ ] `enhance_contrast(image)` — adaptive histogram equalization (CLAHE)
- [ ] `remove_ruled_lines(image)` — detect and remove horizontal ruled lines
- [ ] `segment_zones(image, layout_hints)` — split page into answer zones by question
- [ ] `preprocess_pipeline(image_path)` → returns `{processed_image, zones[], quality_score}`
- [ ] Unit tests with sample images (include 3 test images in `tests/fixtures/`)
- [ ] Log input image quality score, each step's output quality, total latency

### 4.3 Preprocessing Celery Task
- [ ] `preprocess_submission_page(page_id)` Celery task:
  1. Load page from DB
  2. Run `preprocess_pipeline()`
  3. Save processed image to storage
  4. Update `SubmissionPage` with processed_image_path
  5. Trigger next task in chain: HTR
- [ ] Task registered to auto-trigger when a new SubmissionPage is created
- [ ] Verify: upload an image → preprocessing runs automatically → processed image saved

---

## Phase 5 — Handwriting Recognition (HTR)
*Goal: Transcribed text extracted from preprocessed images with confidence scores.*

### 5.1 HTR Result Model
- [ ] `HTRResult` model: `id`, `page_id`, `question_id`, `transcribed_text`, `confidence_score`, `htr_engine_used`, `raw_response_json`, `created_at`
- [ ] Alembic migration

### 5.2 HTR Module
*File: `backend/app/pipeline/htr.py`*
- [ ] `GoogleVisionHTR` class:
  - `transcribe(image_path, zones[])` → list of `{zone_id, text, confidence, bounding_boxes}`
  - Uses Google Vision API `DOCUMENT_TEXT_DETECTION`
  - Handles API errors with retry (exponential backoff, max 3 attempts)
- [ ] `HTRRouter` class:
  - Accepts transcription request
  - If Google Vision fails or returns confidence < 0.5, fall back to TrOCR
  - Returns unified result regardless of which engine ran
- [ ] Confidence scoring: combine Google Vision word-level confidence into zone-level score
- [ ] Unit tests: mock Google Vision API, test confidence calculation, test fallback logic

### 5.3 HTR Celery Task
- [ ] `run_htr_on_page(page_id)` Celery task:
  1. Load processed image + page zones from DB
  2. Run `HTRRouter.transcribe()`
  3. Save `HTRResult` records per question zone
  4. If any zone confidence < 0.7: mark submission as `review_needed`
  5. If all zones >= 0.7: trigger next task: grading
  6. Update submission page status
- [ ] Verify: after preprocessing, HTR auto-runs → text extracted → stored in DB

---

## Phase 6 — AI Grading Engine
*Goal: Transcribed answers graded against rubric by Claude API. Core value delivered.*

### 6.1 Grading Result Model
- [ ] `GradingResult` model: `id`, `submission_id`, `question_id`, `htr_result_id`, `score`, `max_score`, `partial_credit_json`, `ai_feedback`, `ai_reasoning`, `confidence`, `is_overridden`, `override_score`, `override_reason`, `override_by`, `created_at`
- [ ] Alembic migration

### 6.2 Grader Module
*File: `backend/app/pipeline/grader.py`*
- [ ] `build_grading_prompt(question, rubric_criteria, transcribed_answer)` → returns system + user prompt strings
- [ ] `GradingResult` dataclass for structured output parsing
- [ ] `ClaudeGrader` class:
  - `grade_answer(question, rubric, transcribed_text)` → `GradingResult`
  - Calls Claude API (`claude-sonnet-4-20250514`) with structured JSON output
  - Parses and validates JSON response (Pydantic model)
  - Handles API errors + malformed JSON with retry
  - Returns confidence score from Claude's self-assessment in the response
- [ ] `MathVerifier` class (for STEM subjects):
  - Detect if answer contains mathematical expressions
  - Use SymPy to verify mathematical correctness independently
  - Inject verification result into grading context
- [ ] Unit tests: mock Claude API responses, test JSON parsing, test math verification

### 6.3 Feedback Module
*File: `backend/app/pipeline/feedback.py`*
- [ ] `generate_student_feedback(submission_results[])` → overall feedback summary
  - Calls Claude API with all question results
  - Returns: strengths, areas for improvement, overall comment
- [ ] `generate_class_insights(assignment_id)` → class-level analytics narrative
  - Which questions had lowest average scores
  - Common error patterns across students

### 6.4 Grading Celery Task
- [ ] `grade_submission(submission_id)` Celery task:
  1. Load all HTR results for submission
  2. Load assignment questions + rubric
  3. Grade each question via `ClaudeGrader`
  4. If subject is math/science, run `MathVerifier` first
  5. Save all `GradingResult` records
  6. Calculate total score (sum of question scores)
  7. Generate student feedback summary
  8. Update submission status → `graded`
  9. Send SSE notification to teacher
- [ ] End-to-end verify: upload image → preprocess → HTR → grade → DB has results

---

## Phase 7 — Teacher Review & Override
*Goal: Teachers can review AI grades, override them, and finalize submissions.*

### 7.1 Backend — Review API
- [ ] `GET /api/submissions/{id}/grading` — full grading breakdown per question
- [ ] `POST /api/grading/{result_id}/override` — teacher overrides a score
  - Body: `{override_score, override_reason}`
  - Logs override to `GradingResult.is_overridden`, `override_score`, `override_reason`, `override_by`
  - Recalculates submission total score
- [ ] `POST /api/submissions/{id}/finalize` — mark submission as reviewed+finalized
- [ ] `GET /api/assignments/{id}/review-queue` — list submissions needing review (status=review_needed)

### 7.2 Frontend — Grading Review UI
- [ ] Submission review page: side-by-side original image + transcribed text + AI grade
- [ ] Per-question grade card showing: score, rubric criteria breakdown, AI feedback
- [ ] Override UI — click score to edit, add reason, confirm override (highlighted in different color)
- [ ] Review queue page — list of flagged submissions sorted by confidence score
- [ ] Finalize button with confirmation
- [ ] "Time saved" counter on dashboard (estimate based on avg manual grading time)

---

## Phase 8 — Dashboard & Analytics
*Goal: Teacher gets actionable class insights, not just individual grades.*

### 8.1 Backend — Analytics API
- [ ] `GET /api/assignments/{id}/analytics` returns:
  - Average score, min, max, std deviation
  - Score distribution (histogram data)
  - Per-question average score + difficulty rating
  - Questions with lowest average (teaching gap indicators)
  - Students below passing threshold
- [ ] `GET /api/students/{id}/progress` — student's score trend across assignments
- [ ] `GET /api/dashboard/summary` — teacher's overall stats (total graded, pending, avg turnaround)

### 8.2 Frontend — Dashboard
- [ ] Main dashboard page with:
  - Stats cards: assignments active, pending review, graded this week
  - Recent activity feed
  - Quick action buttons
- [ ] Assignment analytics page:
  - Score distribution bar chart (Recharts)
  - Per-question performance heatmap
  - Students needing attention (below threshold) list
  - Exportable results (CSV download)
- [ ] Student profile page:
  - Score history line chart across assignments
  - Strengths / weak areas summary (from AI feedback)
- [ ] Verify: analytics show correct aggregated data

---

## Phase 9 — Student Portal
*Goal: Students can log in and see their own grades and feedback.*

### 9.1 Student Auth
- [ ] Add `student` role to User model
- [ ] `POST /api/auth/student-login` — students log in with roll number + class code
- [ ] Student-scoped auth middleware (can only see own submissions)

### 9.2 Backend — Student API
- [ ] `GET /api/student/submissions` — student's own submissions
- [ ] `GET /api/student/submissions/{id}` — grade breakdown + feedback
- [ ] `POST /api/student/submissions/{id}/flag` — flag a grade for teacher review (with reason)

### 9.3 Frontend — Student Portal
- [ ] Separate login page for students (`/student/login`)
- [ ] Student dashboard: list of graded assignments
- [ ] Grade detail page: score per question, AI feedback, areas for improvement
- [ ] Flag for review UI — select question, add comment, submit
- [ ] Mobile-first design (students likely on phone)

---

## Phase 10 — Hardening, Performance & Production Readiness
*Goal: Production-quality, secure, and scalable.*

### 10.1 Security
- [ ] Rate limiting on all public endpoints (slowapi)
- [ ] Input validation — file type verification beyond extension (magic bytes check)
- [ ] Image size limits enforced at storage layer
- [ ] SQL injection protection audit (all queries via ORM)
- [ ] CORS properly configured for production domain
- [ ] API key rotation plan documented

### 10.2 Performance
- [ ] DB query profiling — add indexes where needed
- [ ] Response caching for analytics endpoints (Redis cache, 5-min TTL)
- [ ] Image thumbnail generation for faster review UI loading
- [ ] Celery task priority queues: urgent (single submission) vs batch

### 10.3 Observability
- [ ] Structured logging with `structlog` throughout backend
- [ ] Pipeline latency tracking: log time for preprocess, HTR, grade per submission
- [ ] Error alerting: failed pipeline tasks get logged with full context
- [ ] `/api/admin/pipeline-stats` endpoint for monitoring

### 10.4 Testing
- [ ] Backend: 80% coverage on services and pipeline modules
- [ ] Frontend: component tests for review UI and rubric builder
- [ ] E2E test: upload → grade → override → finalize full flow
- [ ] Load test: 40 submissions in one batch (simulate full class)

### 10.5 Documentation
- [ ] `docs/API_SPEC.md` — complete API reference (auto-generate from FastAPI OpenAPI)
- [ ] `docs/DEPLOYMENT.md` — production deployment guide
- [ ] `docs/GRADING_PIPELINE.md` — how the pipeline works (for future engineers)
- [ ] Update `README.md` with full local dev setup

---

## Dependency Map (What Blocks What)

```
Phase 0 (Infra)
    └── Phase 1 (Auth)
          └── Phase 2 (Assignments)
                └── Phase 3 (Submissions + Upload)
                      └── Phase 4 (Preprocessing)
                            └── Phase 5 (HTR)
                                  └── Phase 6 (Grading) ← Core value
                                        ├── Phase 7 (Teacher Review)
                                        ├── Phase 8 (Dashboard)
                                        └── Phase 9 (Student Portal)
                                              └── Phase 10 (Hardening)
```

---

## Environment Checklist Before Starting

- [ ] Python 3.11+ installed
- [ ] Node.js 20+ installed
- [ ] Docker Desktop running
- [ ] `.env` created from `.env.example` with real keys filled in:
  - [ ] `ANTHROPIC_API_KEY`
  - [ ] `GOOGLE_VISION_API_KEY`
  - [ ] `JWT_SECRET_KEY` (generate with `openssl rand -hex 32`)
- [ ] Ports free: 3000 (frontend), 8000 (backend), 5432 (postgres), 6379 (redis), 9000 (minio)
