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

    # AI Agent
    OPENAI_API_KEY: str = ""
    OPENAI_BASE_URL: str = "https://api.openai.com/v1"
    OPENAI_MODEL: str = "gpt-4o-mini"
    AI_AGENT_ENABLED: bool = True

    # Security
    ENCRYPTION_KEY: str = "dpdp-sentinel-demo-key-32bytes!!"
    HMAC_SECRET: str = "dpdp-hmac-secret-key-2026"

    # Edge Gateway
    EDGE_GATEWAY_URL: str = "http://localhost:8080"

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()
