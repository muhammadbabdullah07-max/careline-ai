"""Application settings, read from environment variables (or a .env file)."""
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    mongo_uri: str = "mongodb://localhost:27017"
    mongo_db: str = "careline"

    # NFR-S1: JWT access tokens expire after 60 minutes.
    jwt_secret: str = "dev-only-secret-change-me-in-the-env-file-0123456789"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 60

    # US-02 AC 6: lock the account for 15 minutes after 5 consecutive failed attempts.
    max_failed_logins: int = 5
    lockout_minutes: int = 15

    cors_origins: list[str] = ["http://localhost:5173"]


settings = Settings()
