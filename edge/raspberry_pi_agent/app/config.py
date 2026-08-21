from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    BACKEND_URL: str = 'http://localhost:8000'
    API_TOKEN: str = ''
    EDGE_PORT: int = 8080
    EDGE_HOST: str = '0.0.0.0'
    REDACTION_MODE: str = 'REDACT_SENSITIVE_VALUES'
    MAX_QUEUE_SIZE: int = 10000
    RETRY_INTERVAL_SECONDS: int = 5
    MAX_RETRY_BACKOFF_SECONDS: int = 300
    VERIFY_TLS: bool = True
    DB_PATH: str = 'edge_buffer.db'

    class Config:
        env_file = ".env"

settings = Settings()
