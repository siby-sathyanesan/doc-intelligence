from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration loaded from environment variables and `.env`."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    POSTGRES_USER: str
    POSTGRES_PASSWORD: str
    POSTGRES_DB: str
    POSTGRES_HOST: str
    POSTGRES_PORT: int = 5432
    DATABASE_URL: str

    REDIS_URL: str
    TASKIQ_REDIS_URL: str

    MINIO_ROOT_USER: str
    MINIO_ROOT_PASSWORD: str
    MINIO_ENDPOINT: str = "http://minio:9000"
    MINIO_PUBLIC_ENDPOINT: str = "http://localhost:9000"
    MINIO_BUCKET: str = "documents"
    MAX_UPLOAD_BYTES: int = 5 * 1024 * 1024
    ALLOWED_DOCUMENT_EXTENSIONS: str = ".doc,.txt,.pdf,.xls"

    JWT_SECRET: str
    JWT_TTL_SECONDS: int = 3600
    BOOTSTRAP_ADMIN_EMAIL: str
    BOOTSTRAP_ADMIN_PASSWORD: str
    VERIFICATION_TTL_SECONDS: int = 86_400

    SMTP_HOST: str = "mailpit"
    SMTP_PORT: int = 1025
    SMTP_FROM: str = "noreply@doc-intelligence.local"

    OLLAMA_BASE_URL: str = "http://host.docker.internal:11434"
    OLLAMA_MODEL: str = "qwen3:4b"
    TEXT_CHAR_LIMIT: int = 12_000

    CORS_ORIGINS: str = "http://localhost:5173"

    TASKIQ_QUEUE_NAME: str = "app_tasks"
    TASKIQ_CONSUMER_GROUP: str = "app_workers"
    TASKIQ_STREAM_MAXLEN: int = 100_000
    TASKIQ_IDLE_TIMEOUT: int = 600_000
    TASKIQ_RESULT_TTL: int = 3600

    TASKIQ_DASHBOARD_DB_URL: str
    TASKIQ_DASHBOARD_API_TOKEN: str
    # Base URL for DashboardMiddleware (API + worker POST task events here).
    TASKIQ_DASHBOARD_URL: str = "http://taskiq-dashboard:8000"

    @field_validator("DATABASE_URL", "TASKIQ_DASHBOARD_DB_URL")
    @classmethod
    def require_asyncpg_driver(cls, value: str) -> str:
        if not value.startswith("postgresql+asyncpg://"):
            raise ValueError("database URL must use the postgresql+asyncpg driver")
        return value


settings = Settings()  # type: ignore[call-arg]
