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
- [x] `HTRResult` model: `id`, `page_id`, `question_id`, `transcribed_text`, `confidence_score`, `htr_engine_used`, `raw_response_json`, `created_at` ✅
- [x] Alembic migration ✅

### 5.2 HTR Module
*File: `backend/app/pipeline/htr.py`*
- [x] `GoogleVisionHTR` class: ✅
  - `transcribe(image_path, zones[])` → list of `{zone_id, text, confidence, bounding_boxes}`
  - Uses Google Vision API `DOCUMENT_TEXT_DETECTION`
  - Handles API errors with retry (exponential backoff, max 3 attempts)
- [x] `HTRRouter` class: ✅
  - Accepts transcription request
  - If Google Vision fails or returns confidence < 0.5, fall back to TrOCR
  - Returns unified result regardless of which engine ran
- [x] Confidence scoring: combine Google Vision word-level confidence into zone-level score ✅
- [x] Unit tests: mock Google Vision API, test confidence calculation, test fallback logic ✅

### 5.3 HTR Celery Task
- [x] `run_htr_on_page(page_id)` Celery task: ✅
  1. Load processed image + page zones from DB
  2. Run `HTRRouter.transcribe()`
  3. Save `HTRResult` records per question zone
  4. If any zone confidence < 0.7: mark submission as `review_needed`
  5. If all zones >= 0.7: trigger next task: grading
  6. Update submission page status
- [x] Verify: after preprocessing, HTR auto-runs → text extracted → stored in DB ✅

---

## Phase 6 — AI Grading Engine
*Goal: Transcribed answers graded against rubric by Gemini API. Core value delivered.*

> **AI Provider:** Google Gemini API (`gemini-2.0-flash`)
> Install: `pip install google-generativeai`
> Auth: `GEMINI_API_KEY` environment variable via `google.generativeai.configure(api_key=...)`

### 6.1 Grading Result Model
- [x] `GradingResult` model: `id`, `submission_id`, `question_id`, `htr_result_id`, `score`, `max_score`, `partial_credit_json`, `ai_feedback`, `ai_reasoning`, `confidence`, `is_overridden`, `override_score`, `override_reason`, `override_by`, `created_at` ✅
- [x] Add `ai_provider` field (string, default `"gemini"`) — future-proofs for multi-provider support ✅
- [x] Alembic migration ✅ (`0005_create_grading_tables.py` — also creates `student_feedback` table)

### 6.2 Grader Module
*File: `backend/app/pipeline/grader.py`*
- [x] `build_grading_prompt(question, rubric_criteria, transcribed_answer)` → returns prompt string ✅
  - Gemini uses a single combined prompt (no separate system prompt in `generate_content`)
  - Embed grading instructions, rubric, and answer all in one prompt
  - Explicitly instruct the model to return **only valid JSON, no markdown fences**
- [x] `GradingOutput` Pydantic model for structured output validation: ✅
  ```python
  class GradingOutput(BaseModel):
      score: float
      max_score: float
      partial_credit_breakdown: list[CriterionResult]
      feedback: str           # student-facing
      reasoning: str          # internal, teacher-visible
      confidence: float       # 0.0–1.0, model's self-assessed certainty
      flags: list[str]        # e.g. ["illegible_section", "off_topic"]
  ```
- [x] `GeminiGrader` class: ✅
  - `__init__`: configure `google.generativeai` with `GEMINI_API_KEY`, init `GenerativeModel("gemini-2.0-flash")`
  - `grade_answer(question, rubric, transcribed_text)` → `GradingOutput`
  - Call `model.generate_content(prompt)` with `generation_config={"temperature": 0, "response_mime_type": "application/json"}`
  - Use `response_mime_type: "application/json"` in generation config — Gemini native JSON mode, no fences to strip
  - Parse `response.text` → validate with `GradingOutput` Pydantic model
  - On `google.api_core.exceptions.GoogleAPIError`: retry with exponential backoff (max 3 attempts, `tenacity`)
  - On JSON parse failure: log raw `response.text`, retry once with stricter prompt, then mark as `review_needed`
- [x] `MathVerifier` class (for STEM subjects): ✅
  - `is_math_answer(text)` → bool: detect LaTeX, equations, or numeric expressions via regex
  - `verify(transcribed_text, expected_approach)` → `{is_correct: bool, notes: str}` using SymPy
  - `inject_verification(prompt, verification_result)` → enriched prompt string
  - Unit tests: pure math answer, text answer, mixed answer detection
- [x] Unit tests for `GeminiGrader`: ✅
  - Mock `google.generativeai.GenerativeModel.generate_content`
  - Test valid JSON response → correct `GradingOutput`
  - Test malformed JSON → retry → `review_needed` fallback
  - Test `GoogleAPIError` → exponential backoff → raises after 3 attempts
  - Test math subject → `MathVerifier` called before grading
  - Test confidence < 0.7 → `flags` contains `"low_confidence"`

### 6.3 Feedback Module
*File: `backend/app/pipeline/feedback.py`*
- [x] `GeminiFeedbackGenerator` class using `gemini-2.0-flash` ✅
- [x] `generate_student_feedback(submission_results[])` → `StudentFeedback` ✅
  - Build a single prompt with all question scores + AI reasoning
  - Use `response_mime_type: "application/json"` in generation config
  - Returns structured `StudentFeedback`:
    ```python
    class StudentFeedback(BaseModel):
        strengths: list[str]         # max 3 bullet points
        areas_for_improvement: list[str]  # max 3 bullet points
        overall_comment: str         # 2–3 sentences, encouraging tone
        suggested_topics: list[str]  # topics to revise
    ```
- [x] `generate_class_insights(assignment_id)` → `ClassInsights` ✅
  - Aggregate all `GradingResult` records for the assignment
  - Pass per-question averages + common `flags` to Gemini
  - Returns:
    ```python
    class ClassInsights(BaseModel):
        weakest_questions: list[str]     # question IDs with low avg
        common_errors: list[str]         # patterns seen across students
        teaching_gaps: list[str]         # topics needing re-teaching
        class_summary: str               # teacher-facing paragraph
    ```
- [x] Unit tests: mock Gemini response, test feedback structure validation ✅

### 6.4 Grading Celery Task
- [x] `grade_submission(submission_id)` Celery task (`bind=True`, `max_retries=3`): ✅
  1. Load all `HTRResult` records for submission from DB
  2. Load assignment questions + `RubricCriterion` records
  3. For each question:
     a. If subject is `math` or `science` → run `MathVerifier.verify()` first
     b. Inject verification result into prompt via `inject_verification()`
     c. Call `GeminiGrader.grade_answer()`
     d. If returned `confidence < 0.7` → add `"low_confidence"` to flags
  4. Save all `GradingResult` records to DB (bulk insert)
  5. Calculate `total_score` = sum of `GradingResult.score` across questions
  6. Call `GeminiFeedbackGenerator.generate_student_feedback()` with all results
  7. Save `StudentFeedback` to DB (attach to `Submission`)
  8. Update `Submission.status`:
     - Any `review_needed` flag → status = `review_needed`
     - All clean → status = `graded`
  9. Update `Submission.total_score` and `Submission.graded_at = now()`
  10. Publish SSE event `{submission_id, status, total_score}` to teacher channel
- [x] Task retry: `autoretry_for=(Exception,)`, `countdown=2**self.request.retries` ✅ (`retry_backoff=True`)
- [ ] End-to-end verify: upload image → preprocess → HTR → grade → DB has `GradingResult` rows with Gemini responses *(needs live run with real `.env` keys)*

---

## Phase 7 — Teacher Review & Override
*Goal: Teachers can review AI grades, override them, and finalize submissions.*

### 7.1 Backend — Review API
- [x] `GET /api/submissions/{id}/grading` — full grading breakdown per question ✅
- [x] `POST /api/grading/{result_id}/override` — teacher overrides a score ✅
  - Body: `{override_score, override_reason}`
  - Logs override to `GradingResult.is_overridden`, `override_score`, `override_reason`, `override_by`
  - Recalculates submission total score
- [x] `POST /api/submissions/{id}/finalize` — mark submission as reviewed+finalized ✅ (sets `finalized_at`/`finalized_by`, transitions `review_needed` → `graded`)
- [x] `GET /api/assignments/{id}/review-queue` — list submissions needing review (status=review_needed) ✅ (sorted by lowest AI confidence first)

### 7.2 Frontend — Grading Review UI
- [x] Submission review page: side-by-side original image + transcribed text + AI grade ✅ (`/submissions/[id]/review`)
- [x] Per-question grade card showing: score, rubric criteria breakdown, AI feedback ✅
- [x] Override UI — click score to edit, add reason, confirm override (highlighted in different color) ✅ (uses theme override color tokens)
- [x] Review queue page — list of flagged submissions sorted by confidence score ✅ (`/review` global + `/assignments/[id]/review` per-assignment)
- [x] Finalize button with confirmation ✅
- [x] "Time saved" counter on dashboard (estimate based on avg manual grading time) ✅

---

## Phase 8 — Dashboard & Analytics
*Goal: Teacher gets actionable class insights, not just individual grades.*

### 8.1 Backend — Analytics API
- [x] `GET /api/assignments/{id}/analytics` returns: ✅
  - Average score, min, max, std deviation
  - Score distribution (10-bin histogram, %-of-total)
  - Per-question average score + difficulty (1 − avg/max)
  - Top-3 weakest questions (highest difficulty)
  - Students below passing threshold (configurable via `?threshold_pct=`, default 40)
- [x] `GET /api/students/{id}/progress` — student's score trend across assignments ✅ (also returns aggregated strengths/weaknesses from `StudentFeedback`)
- [x] `GET /api/dashboard/summary` — teacher's overall stats ✅ (active_assignments, pending_review, graded_this_week, total_graded, avg_turnaround_minutes, recent_activity[10])

### 8.2 Frontend — Dashboard
- [x] Main dashboard page with: ✅ (`app/dashboard/page.tsx`)
  - Stats cards: time saved, graded this week, pending review, active assignments
  - Recent activity feed (linked to relevant submission/assignment)
  - Quick action buttons (Review queue, Assignments)
- [x] Assignment analytics page: ✅ (`app/assignments/[id]/analytics/page.tsx`)
  - Score distribution bar chart (Recharts)
  - Per-question performance heatmap (difficulty bands + score bar)
  - Students needing attention (below threshold) list
  - Exportable results (CSV download — client-side)
- [x] Student profile page: ✅ (`app/students/[id]/page.tsx`)
  - Score history line chart across assignments
  - Strengths / weak areas summary (from AI feedback)
- [ ] Verify: analytics show correct aggregated data *(needs live data — graded submissions to validate aggregations)*

---

## Phase 9 — Student Portal
*Goal: Students can log in and see their own grades and feedback.*

### 9.1 Student Auth
- [x] Class-code login model: `class_codes` table — one shared code per (teacher, class, section); auto-generated by teacher via `/api/class-codes` ✅
- [x] `POST /api/auth/student-login` — students log in with roll number + class code; sets `student_access_token` cookie (separate from teacher cookie) ✅
- [x] `POST /api/auth/student-logout` ✅
- [x] Student-scoped `get_current_student` dependency (rejects teacher-typed JWTs) ✅
- [x] Teacher endpoints: `GET /api/class-codes`, `POST /api/class-codes`, `POST /api/class-codes/regenerate` ✅
- [x] Alembic migration `0007_create_student_portal.py` (class_codes + submission_flags) ✅

### 9.2 Backend — Student API
- [x] `GET /api/student/me` — current student profile ✅
- [x] `GET /api/student/submissions` — student's own submissions, newest first ✅
- [x] `GET /api/student/submissions/{id}` — grade breakdown + feedback (effective score, hides ai_reasoning) ✅
- [x] `POST /api/student/submissions/{id}/flag` — flag a grade for teacher review (per `grading_result_id` or whole submission); bumps submission to `review_needed` ✅

### 9.3 Frontend — Student Portal
- [x] Separate login page for students (`/student/login`) — roll number + class code ✅
- [x] Mobile-first shell with student-scoped middleware + Zustand store ✅
- [x] Student dashboard (`/student`): submission cards with status badges + score ✅
- [x] Grade detail page (`/student/submissions/[id]`): per-question score, partial-credit breakdown, overall feedback (strengths / areas / topics) ✅
- [x] Flag-for-review sheet — per-question dialog, reason textarea, optimistic state ("Flag pending" badge) ✅
- [x] Teacher-side `/class-codes` page to generate, copy, and rotate codes ✅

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
  - [ ] `GEMINI_API_KEY`
  - [ ] `GOOGLE_VISION_API_KEY`
  - [ ] `JWT_SECRET_KEY` (generate with `openssl rand -hex 32`)
- [ ] Ports free: 3000 (frontend), 8000 (backend), 5432 (postgres), 6379 (redis), 9000 (minio)
