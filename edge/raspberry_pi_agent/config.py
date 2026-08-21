import os

class Settings:
    BACKEND_URL: str = os.getenv("BACKEND_URL", "http://localhost:8000")
    HMAC_SECRET: str = os.getenv("HMAC_SECRET", "default-secret-key")
    GATEWAY_PORT: int = int(os.getenv("GATEWAY_PORT", "8080"))

settings = Settings()
