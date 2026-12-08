"""Application settings from environment variables (12-factor style).

Every value can be set in the environment or in a local ``.env`` file
(see ``.env.example``). Nothing environment-specific is hardcoded in the code.
"""

from functools import lru_cache
from typing import Literal

from pydantic import AliasChoices, Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

Environment = Literal["development", "test", "production"]
LogLevel = Literal["DEBUG", "INFO", "WARNING", "ERROR"]


class Settings(BaseSettings):
    """Configuration of the hotel booking application."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "Hotel Booking"
    # APP_ENV is the main name; ENVIRONMENT is accepted as well.
    app_env: Environment = Field(
        default="development", validation_alias=AliasChoices("APP_ENV", "ENVIRONMENT")
    )
    database_url: str = "sqlite:///hotel.db"
    log_level: LogLevel = "INFO"
    host: str = "127.0.0.1"
    port: int = Field(default=8000, ge=1, le=65535)
    allowed_origins: list[str] = Field(default_factory=list)
    # A secret is read from the environment only and never printed or logged.
    payment_api_key: SecretStr | None = None

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"

    @property
    def reload(self) -> bool:
        """Auto-reload only in development, never in production."""
        return self.app_env == "development"


@lru_cache
def get_settings() -> Settings:
    """Settings are read once per process and then reused."""
    return Settings()
