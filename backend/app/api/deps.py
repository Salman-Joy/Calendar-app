from collections.abc import Callable
from datetime import UTC, datetime
from typing import Annotated

from fastapi import Depends, Header
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.errors import APIError
from app.core.security import ApiKeyPrincipal, ensure_scopes, extract_prefix, is_key_match
from app.repositories.api_key_repository import ApiKeyRepository
from app.services.api_key_service import ApiKeyService

DBSession = Annotated[Session, Depends(get_db)]



def authenticate_api_key(db: Session, raw_api_key: str | None) -> ApiKeyPrincipal:
    if not raw_api_key:
        raise APIError(401, "api_key_required", "Missing X-API-Key header")

    prefix = extract_prefix(raw_api_key)
    if not prefix:
        raise APIError(401, "api_key_invalid", "Malformed API key")

    repo = ApiKeyRepository(db)
    service = ApiKeyService(repo)

    api_key = repo.get_by_prefix(prefix)
    if not api_key:
        raise APIError(401, "api_key_invalid", "Invalid API key")

    service.validate_active(api_key)
    if not is_key_match(raw_api_key, api_key.key_hash):
        raise APIError(401, "api_key_invalid", "Invalid API key")

    api_key.last_used_at = datetime.now(UTC)
    db.flush()

    return ApiKeyPrincipal(api_key_id=str(api_key.id), name=api_key.name, scopes=set(api_key.scopes or []))


def get_current_principal(
    db: DBSession,
    x_api_key: Annotated[str | None, Header(alias="X-API-Key")] = None,
) -> ApiKeyPrincipal:
    return authenticate_api_key(db, x_api_key)



def require_scopes(*required_scopes: str) -> Callable:
    required = set(required_scopes)

    def dependency(principal: Annotated[ApiKeyPrincipal, Depends(get_current_principal)]) -> ApiKeyPrincipal:
        try:
            ensure_scopes(principal, required)
        except PermissionError as exc:
            raise APIError(403, "insufficient_scope", str(exc)) from exc
        return principal

    return dependency
