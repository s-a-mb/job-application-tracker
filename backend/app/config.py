
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parents[1]

class Settings(BaseSettings):
    database_url: str = "postgresql+psycopg://taskrunner:devpassword@localhost:5433/taskrunner"
    redis_url: str = "redis://localhost:6379/0"

    gmail_client_id: str | None = None
    gmail_client_secret: str | None = None
    gmail_redirect_uri: str ="http://localhost:8000/auth/gmail/callback"

    token_encryption_key: str | None = None

    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
    )

settings = Settings()