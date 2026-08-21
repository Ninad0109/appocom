"""DPDP Privacy Sentinel - Configuration"""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Database
    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/appocom"

    # Redis
    REDIS_URL: str = "redis://localhost:6379"
    REDIS_STREAM_KEY: str = "privacy_events_stream"
    REDIS_CONSUMER_GROUP: str = "compliance_workers"
    REDIS_STREAM_MAXLEN: int = 1_000_000

    # API
    API_PREFIX: str = "/api/v1"
    CORS_ORIGINS: list[str] = ["http://localhost:5173"]

    # Compliance
    DEFAULT_RETENTION_DAYS: int = 30
    PII_CONFIDENCE_THRESHOLD: float = 0.5

    # WebSocket
    WS_BROADCAST_CHANNEL: str = "violations"
    WS_THROTTLE_MS: int = 200

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()
