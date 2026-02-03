"""Application configuration."""
from pydantic_settings import BaseSettings
from pathlib import Path


class Settings(BaseSettings):
    """Application settings."""

    # Application
    app_name: str = "Legal Tabular Review API"
    debug: bool = True

    # Database
    database_url: str = "sqlite+aiosqlite:///./legal_review.db"

    # File storage
    upload_dir: Path = Path("./uploads")

    # LLM (optional - uses mock if not set)
    anthropic_api_key: str = ""

    class Config:
        env_file = ".env"
        extra = "ignore"


settings = Settings()

# Ensure upload directory exists
settings.upload_dir.mkdir(parents=True, exist_ok=True)
