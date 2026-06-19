"""Application configuration loaded from environment / .env file."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    app_name: str = "DRG ERP"
    debug: bool = True

    # Default to a local SQLite file so the app runs with zero setup.
    # Override with a PostgreSQL URL in production.
    database_url: str = "sqlite:///./drg.db"


settings = Settings()
