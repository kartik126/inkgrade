# Database Rules

## Schema Rules
- Every new table needs: `id UUID PRIMARY KEY DEFAULT gen_random_uuid()`, `created_at TIMESTAMPTZ DEFAULT now()`, `updated_at TIMESTAMPTZ DEFAULT now()`
- Tables that store user-generated content need `deleted_at TIMESTAMPTZ NULL` (soft delete)
- Foreign keys always have explicit `ON DELETE` behavior defined

## Migration Rules
- NEVER modify the database directly — always use Alembic
- Migration file naming: Alembic auto-generates, do not rename
- Each migration must be reversible — always implement `downgrade()`
- Run `alembic upgrade head` and `alembic downgrade -1` and back to verify before committing

## Query Rules
- Use SQLAlchemy ORM for all CRUD operations
- Raw SQL only allowed in `backend/app/services/analytics.py` for complex aggregations
- Always use `select()` with explicit columns for large tables — never `SELECT *`
- Pagination required on all list endpoints: default `limit=20`, max `limit=100`
- Always filter by `deleted_at IS NULL` on soft-deleted tables

## Indexes Required (create in migrations)
```sql
-- Add these indexes when creating each table
CREATE INDEX idx_assignments_teacher_id ON assignments(teacher_id);
CREATE INDEX idx_submissions_assignment_id ON submissions(assignment_id);
CREATE INDEX idx_submissions_student_id ON submissions(student_id);
CREATE INDEX idx_submissions_status ON submissions(status);
CREATE INDEX idx_grading_results_submission_id ON grading_results(submission_id);
CREATE INDEX idx_htr_results_page_id ON htr_results(page_id);
```

## JSONB Fields
These fields are intentionally JSONB — do not normalize further:
- `RubricCriterion.description` can stay simple, but `GradingResult.partial_credit_json` is JSONB
- `HTRResult.raw_response_json` — full API response for debugging
- Query JSONB fields with `->` and `->>`operators in analytics queries
