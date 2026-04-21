from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.domain.models import ApiKey


class ApiKeyRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create(self, *, name: str, key_prefix: str, key_hash: str, scopes: list[str], expires_at: datetime | None) -> ApiKey:
        api_key = ApiKey(
            name=name,
            key_prefix=key_prefix,
            key_hash=key_hash,
            scopes=scopes,
            expires_at=expires_at,
        )
        self.db.add(api_key)
        self.db.flush()
        return api_key

    def list_active(self) -> list[ApiKey]:
        stmt = select(ApiKey).where(ApiKey.is_active.is_(True)).order_by(ApiKey.created_at.desc())
        return list(self.db.scalars(stmt))

    def get_by_id(self, api_key_id: UUID) -> ApiKey | None:
        return self.db.get(ApiKey, api_key_id)

    def get_by_prefix(self, key_prefix: str) -> ApiKey | None:
        stmt = select(ApiKey).where(ApiKey.key_prefix == key_prefix, ApiKey.is_active.is_(True))
        return self.db.scalar(stmt)

    def count_active(self) -> int:
        stmt = select(func.count()).select_from(ApiKey).where(ApiKey.is_active.is_(True))
        return int(self.db.scalar(stmt) or 0)

    def touch_last_used(self, api_key: ApiKey) -> None:
        api_key.last_used_at = datetime.now(UTC)
        self.db.flush()
