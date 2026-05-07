# Pipeline Rules — AI Grading Pipeline

## Critical Rules for `backend/app/pipeline/`

### Confidence Thresholds
- HTR confidence < 0.7 → ALWAYS flag for human review, NEVER auto-grade
- Grader confidence < 0.6 → mark result with `needs_review=True` flag
- Preprocessor quality score < 0.5 → reject image, ask teacher to re-upload

### Step Ordering (Non-Negotiable)
Every submission page MUST go through steps in this exact order:
1. `preprocessor.preprocess_pipeline()` 
2. `htr.HTRRouter.transcribe()`
3. `grader.ClaudeGrader.grade_answer()` (only if HTR confidence >= 0.7)
4. `feedback.generate_student_feedback()`

Skipping any step is a bug, not an optimization.

### Error Handling in Pipeline
- Each step must catch its own exceptions and update the DB with error state
- A failed step on ONE question should NOT fail the entire submission
- Log: step name, input hash, error message, timestamp for every failure
- Failed steps → submission status = `partial_grade`, not `failed`

### Claude API Call Rules
- Always use `claude-sonnet-4-20250514` model
- Always set `max_tokens: 1000` for grading calls
- Always parse response as JSON — wrap in try/catch, log raw response on parse failure
- Never call Claude API from a web request thread — only from Celery workers
- Include `temperature: 0` for grading (determinism matters more than creativity)

### Celery Task Rules
- All pipeline tasks must be `@celery.task(bind=True, max_retries=3)`
- Use `countdown=2**self.request.retries` for exponential backoff
- Always pass `submission_id` or `page_id` as task arguments — never pass large objects
- Load data fresh from DB at task start — do not trust data passed from previous task
