"""Application configuration via environment variables."""

from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """All application settings, loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # App
    app_env: str = "development"
    log_level: str = "INFO"
    debug: bool = False

    # Database
    database_url: str = (
        "postgresql+asyncpg://flightscanner:flightscanner@localhost:5432/flightscanner"
    )

    # For tests: override with sqlite
    database_url_test: str = "sqlite+aiosqlite:///test.db"

    # Redis
    redis_url: str = "redis://localhost:6379/0"

    # Flight API keys
    amadeus_api_key: str = ""
    amadeus_api_secret: str = ""
    kiwi_api_key: str = ""
    serpapi_api_key: str = ""

    @property
    def is_development(self) -> bool:
        return self.app_env == "development"


settings = Settings()
