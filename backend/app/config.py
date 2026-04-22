from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    mongo_uri: str
    mongo_db_name: str
    calendar_api_key: str
    timezone: str
    cors_origins: str | list[str]
    testing: bool
    use_mongomock: bool

    @staticmethod
    def _parse_bool(value: str | None, default: bool = False) -> bool:
        if value is None:
            return default
        return value.strip().lower() in {"1", "true", "yes", "on"}

    @classmethod
    def from_env(cls) -> "Settings":
        cors = os.getenv("CORS_ORIGINS", "*")
        cors_origins: str | list[str]
        if cors == "*":
            cors_origins = "*"
        else:
            cors_origins = [origin.strip() for origin in cors.split(",") if origin.strip()]

        return cls(
            mongo_uri=os.getenv("MONGO_URI", "mongodb://localhost:27017"),
            mongo_db_name=os.getenv("MONGO_DB_NAME", "calendar_app"),
            calendar_api_key=os.getenv("CALENDAR_API_KEY", "dev-api-key"),
            timezone=os.getenv("TZ", "Asia/Dhaka"),
            cors_origins=cors_origins,
            testing=cls._parse_bool(os.getenv("TESTING"), default=False),
            use_mongomock=cls._parse_bool(os.getenv("USE_MONGOMOCK"), default=False),
        )
