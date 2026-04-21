from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "Calendar Booking API"
    api_v1_prefix: str = "/v1"
    environment: str = "development"
    log_level: str = "INFO"

    database_url: str = "postgresql+psycopg://calendar:calendar@localhost:5432/calendar"

    api_key_hash_salt: str = "change-me"
    booking_granularity_minutes: int = 15
    booking_horizon_days: int = 90
    booking_lead_time_minutes: int = 15
    booking_cancel_cutoff_minutes: int = 30
    booking_reschedule_cutoff_minutes: int = 30

    default_timezone: str = "UTC"
    cors_origins: list[str] = Field(default_factory=lambda: ["http://localhost:5173"])


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
