# FastAPI application entry point — configures middleware, routers, and startup events.
from contextlib import asynccontextmanager

import structlog
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware

from app.config import settings
from app.rate_limit import limiter
from app.routers import (
    admin,
    analytics,
    assignments,
    auth,
    class_codes,
    grading,
    student_portal,
    students,
)

logger = structlog.get_logger()


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("startup", env=settings.APP_ENV)
    yield
    logger.info("shutdown")


app = FastAPI(
    title="GradeAI API",
    version="0.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# Rate limiting — slowapi attaches itself to the app state so the @limiter.limit
# decorator can resolve the limiter from request.app.state.
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
app.add_middleware(SlowAPIMiddleware)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(assignments.router)
app.include_router(students.router)
app.include_router(grading.router)
app.include_router(analytics.router)
app.include_router(class_codes.router)
app.include_router(student_portal.router)
app.include_router(admin.router)


@app.get("/health")
async def health_check():
    """Liveness probe — returns service status."""
    return {"status": "ok", "env": settings.APP_ENV}
