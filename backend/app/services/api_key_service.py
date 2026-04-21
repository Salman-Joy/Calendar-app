from datetime import UTC, datetime
from uuid import UUID

from app.core.errors import APIError
from app.core.security import generate_api_key
from app.repositories.api_key_repository import ApiKeyRepository


class ApiKeyService:
    def __init__(self, repo: ApiKeyRepository) -> None:
        self.repo = repo

    def create(self, *, name: str, scopes: list[str], expires_at: datetime | None) -> tuple[object, str]:
        raw_key, prefix, key_hash = generate_api_key()
        api_key = self.repo.create(
            name=name,
            key_prefix=prefix,
            key_hash=key_hash,
            scopes=scopes,
            expires_at=expires_at,
        )
        return api_key, raw_key

    def rotate(self, api_key_id: UUID) -> tuple[object, str]:
        api_key = self.repo.get_by_id(api_key_id)
        if not api_key or not api_key.is_active:
            raise APIError(404, "not_found", "API key not found")

        raw_key, prefix, key_hash = generate_api_key()
        api_key.key_prefix = prefix
        api_key.key_hash = key_hash
        api_key.last_used_at = None
        return api_key, raw_key

    def deactivate(self, api_key_id: UUID) -> None:
        api_key = self.repo.get_by_id(api_key_id)
        if not api_key:
            raise APIError(404, "not_found", "API key not found")
        api_key.is_active = False

    def validate_active(self, api_key: object) -> None:
        if not api_key.is_active:
            raise APIError(401, "api_key_inactive", "API key is inactive")
        if api_key.expires_at and api_key.expires_at <= datetime.now(UTC):
            raise APIError(401, "api_key_expired", "API key has expired")
