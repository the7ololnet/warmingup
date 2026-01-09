from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # App
    app_env: str = "development"
    api_prefix: str = "/api/v1"

    # Security
    fernet_key: str  # must be set in env

    # Database
    database_url: str = "postgresql+asyncpg://mailflow:mailflow@postgres:5432/mailflow"

    # Redis
    redis_url: str = "redis://redis:6379/0"

    # OpenAI
    openai_api_key: str | None = None
    openai_model: str = "gpt-4o-mini"

    # PowerMTA (optional)
    pmta_http_base_url: str | None = None
    pmta_http_token: str | None = None
    pmta_webhook_secret: str | None = None


settings = Settings()

