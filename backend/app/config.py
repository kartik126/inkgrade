# Application settings loaded from environment variables via pydantic-settings.
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Look for .env in parent dir first (when running from backend/), then current dir
    model_config = SettingsConfigDict(env_file=["../.env", ".env"], env_file_encoding="utf-8", extra="ignore")

    # Database (Supabase — set in .env)
    DATABASE_URL: str = ""
    DATABASE_URL_DIRECT: str = ""  # used by Alembic for migrations (direct, non-pooled)

    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"

    # Celery
    CELERY_BROKER_URL: str = "redis://localhost:6379/0"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/1"

    # AI Services
    GEMINI_API_KEY: str = ""
    GOOGLE_VISION_API_KEY: str = ""

    # Storage
    STORAGE_BACKEND: str = "local"
    LOCAL_STORAGE_PATH: str = "./uploads"
    S3_BUCKET: str = "grading-ai-uploads"
    S3_ENDPOINT_URL: str = "http://localhost:9000"
    S3_ACCESS_KEY: str = "minioadmin"
    S3_SECRET_KEY: str = "minioadmin"

    # Auth
    JWT_SECRET_KEY: str = "dev-secret-change-in-production"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60

    # App
    APP_ENV: str = "development"
    LOG_LEVEL: str = "INFO"

    # Comma-separated list of origins, used in production. Ignored in dev.
    # Example: CORS_ORIGINS_PROD="https://app.example.com,https://admin.example.com"
    CORS_ORIGINS_PROD: str = ""

    @property
    def CORS_ORIGINS(self) -> List[str]:
        if self.APP_ENV == "development":
            return ["http://localhost:3000", "http://localhost:80", "http://localhost"]
        return [o.strip() for o in self.CORS_ORIGINS_PROD.split(",") if o.strip()]


settings = Settings()
