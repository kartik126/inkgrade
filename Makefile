.PHONY: install dev backend frontend migrate worker migration migrate-sql clean

# First-time setup — install all dependencies
install:
	@echo "→ Installing backend dependencies..."
	cd backend && python3 -m venv .venv && .venv/bin/pip install -q -r requirements.txt
	@echo "→ Installing frontend dependencies..."
	cd frontend && npm install
	@echo "→ Copying .env if missing..."
	@test -f .env || cp .env.example .env && echo "  Created .env from .env.example — fill in your keys"
	@echo "✓ Done. Run 'make dev' to start."

_KILL_DEV = pkill -9 -f "node_modules/.bin/next" 2>/dev/null; pkill -9 -f "uvicorn app.main:app" 2>/dev/null; pkill -9 -f "celery -A app.workers" 2>/dev/null; true

# Start backend + frontend + Celery worker together.
# Pre-flight kills any stale next/uvicorn/celery processes by name (more reliable than
# killing by port, which misses parent processes that hold sockets open).
# Trap fires on INT/TERM/EXIT so closing the terminal always cleans up.
# Pre-flight Redis ping warns if the broker isn't reachable — the worker will boot but stay idle.
dev:
	@echo "→ Starting backend on http://localhost:8000"
	@echo "→ Starting frontend on http://localhost:3000"
	@echo "→ Starting Celery worker (queue: pipeline)"
	@redis-cli ping >/dev/null 2>&1 || echo "  ⚠ Redis not reachable on localhost:6379 — worker will be idle. Start it with: brew services start redis"
	@$(_KILL_DEV)
	@trap '$(_KILL_DEV); exit 0' INT TERM EXIT; \
	  (cd backend && .venv/bin/uvicorn app.main:app --reload --port 8000) & \
	  (cd frontend && npm run dev) & \
	  (cd backend && .venv/bin/celery -A app.workers.celery_app:celery worker --loglevel=info -Q pipeline --concurrency=2) & \
	  wait

# Kill any stale next/uvicorn dev processes from a previous run
clean:
	@$(_KILL_DEV)
	@echo "✓ Dev processes killed"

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
