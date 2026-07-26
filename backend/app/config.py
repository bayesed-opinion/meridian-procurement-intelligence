from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# backend/app/config.py -> parents[1] == repo root, regardless of the
# process's cwd (uvicorn/alembic/pytest are invoked from different dirs).
_REPO_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    DATABASE_URL: str = "postgresql+asyncpg://meridian:password@localhost:5432/meridian"
    GEMINI_API_KEY: str = ""
    APP_ENV: str = "development"
    SECRET_KEY: str = "dev_secret_key_change_in_prod"
    GOOGLE_APPLICATION_CREDENTIALS: str = ""
    UPLOAD_DIR: str = str(_REPO_ROOT / "uploads")
    # Comma-separated in .env, e.g. CORS_ORIGINS=http://localhost:5173,http://localhost:3000
    # Default matches docker-compose.yml's frontend service (Vite on 5173).
    CORS_ORIGINS: str = "http://localhost:5173"

    @property
    def cors_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]


settings = Settings()
