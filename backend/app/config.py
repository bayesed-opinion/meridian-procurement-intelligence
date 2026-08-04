"""Meridian application configuration using pydantic-settings."""

from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    """Application settings loaded from environment variables and .env file."""

    # Database
    DATABASE_URL: str = "postgresql+asyncpg://meridian:password@localhost:5432/meridian"
    DB_ECHO: bool = False

    # App
    APP_ENV: str = "development"
    SECRET_KEY: str = "dev_secret_key_change_in_prod"

    # GCP Configuration
    GOOGLE_APPLICATION_CREDENTIALS: str = "credentials/gcp_service_account.json"
    GOOGLE_CLOUD_PROJECT: str = "meridian-hackathon-2026"

    # Feature Flags
    DEMO_MODE: bool = False

    # File Storage
    UPLOAD_DIR: str = "uploads"

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "extra": "ignore",
    }


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()


# Module-level convenience instance
settings = Settings()
