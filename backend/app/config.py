from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    DATABASE_URL: str = "postgresql+asyncpg://meridian:password@localhost:5432/meridian"
    GEMINI_API_KEY: str = ""
    APP_ENV: str = "development"
    SECRET_KEY: str = "dev_secret_key_change_in_prod"
    GOOGLE_APPLICATION_CREDENTIALS: str = ""
    # Comma-separated in .env, e.g. CORS_ORIGINS=http://localhost:5173,http://localhost:3000
    # Default matches docker-compose.yml's frontend service (Vite on 5173).
    CORS_ORIGINS: str = "http://localhost:5173"

    @property
    def cors_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]


settings = Settings()
