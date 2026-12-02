"""Application settings loaded from environment variables (never hard-code secrets)."""

from functools import lru_cache

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_prefix="FIP_", extra="ignore")

    app_name: str = "Funding Intelligence Platform"
    environment: str = "development"
    database_url: str = "postgresql+psycopg://fip:fip@localhost:5432/fip"
    cors_origins: list[str] = ["http://localhost:5173"]

    # Auth. secret_key MUST be overridden outside development (checked at startup).
    secret_key: SecretStr = SecretStr("dev-only-insecure-secret-key-change-me")
    access_token_ttl_minutes: int = 60 * 12
    cookie_secure: bool = False
    login_max_attempts: int = 10
    login_window_seconds: int = 300
    login_max_per_ip: int = 50
    register_max_per_ip: int = 10
    register_window_seconds: int = 3600

    # AI gateway (optional: features are disabled when no key is set).
    anthropic_api_key: SecretStr | None = None
    ai_model: str = "claude-opus-5-5"
    ai_monthly_request_limit: int = 100

    @property
    def is_production(self) -> bool:
        return self.environment == "production"


@lru_cache
def get_settings() -> Settings:
    return Settings()
