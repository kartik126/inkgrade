.PHONY: install dev backend frontend migrate

# First-time setup — install all dependencies
install:
	@echo "→ Installing backend dependencies..."
	cd backend && python3 -m venv .venv && .venv/bin/pip install -q -r requirements.txt
	@echo "→ Installing frontend dependencies..."
	cd frontend && npm install
	@echo "→ Copying .env if missing..."
	@test -f .env || cp .env.example .env && echo "  Created .env from .env.example — fill in your keys"
	@echo "✓ Done. Run 'make dev' to start."

# Start backend + frontend together
dev:
	@echo "→ Starting backend on http://localhost:8000"
	@echo "→ Starting frontend on http://localhost:3000"
	@trap 'kill 0' INT; \
	  (cd backend && .venv/bin/uvicorn app.main:app --reload --port 8000) & \
	  (cd frontend && npm run dev) & \
	  wait

# Run only the backend
backend:
	cd backend && .venv/bin/uvicorn app.main:app --reload --port 8000

# Run only the frontend
frontend:
	cd frontend && npm run dev

# Generate a new Alembic migration file (run after changing models)
migration:
	cd backend && .venv/bin/alembic revision --autogenerate -m "$(name)"

# Run the Celery pipeline worker
worker:
	cd backend && .venv/bin/celery -A app.workers.celery_app:celery worker --loglevel=info -Q pipeline --concurrency=2

# Print the SQL for the next pending migration (paste into Supabase SQL Editor)
# Supabase free tier uses IPv6-only direct connections — run SQL manually via dashboard
migrate-sql:
	cd backend && .venv/bin/alembic upgrade head --sql 2>/dev/null
