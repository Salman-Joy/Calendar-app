from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Header, status

from app.api.deps import DBSession, authenticate_api_key, require_scopes
from app.core.errors import APIError
from app.core.security import ensure_scopes
from app.core.security import ApiKeyPrincipal
from app.repositories.api_key_repository import ApiKeyRepository
from app.schemas.api_keys import (
    ApiKeyCreateRequest,
    ApiKeyCreateResponse,
    ApiKeyResponse,
    ApiKeyRotateResponse,
)
from app.schemas.responses import DeleteResponse
from app.services.api_key_service import ApiKeyService

router = APIRouter(prefix="/api-keys", tags=["api-keys"])


@router.post("", response_model=ApiKeyCreateResponse, status_code=status.HTTP_201_CREATED)
def create_api_key(
    payload: ApiKeyCreateRequest,
    db: DBSession,
    x_api_key: Annotated[str | None, Header(alias="X-API-Key")] = None,
) -> ApiKeyCreateResponse:
    repo = ApiKeyRepository(db)
    if repo.count_active() > 0:
        principal = authenticate_api_key(db, x_api_key)
        try:
            ensure_scopes(principal, {"admin"})
        except PermissionError as exc:
            raise APIError(403, "insufficient_scope", str(exc)) from exc

    service = ApiKeyService(repo)
    api_key, raw_key = service.create(name=payload.name, scopes=payload.scopes, expires_at=payload.expires_at)
    db.commit()
    db.refresh(api_key)
    return ApiKeyCreateResponse(api_key=ApiKeyResponse.model_validate(api_key), raw_key=raw_key)


@router.get("", response_model=list[ApiKeyResponse])
def list_api_keys(
    db: DBSession,
    principal: Annotated[ApiKeyPrincipal, Depends(require_scopes("admin"))],
) -> list[ApiKeyResponse]:
    repo = ApiKeyRepository(db)
    items = repo.list_active()
    return [ApiKeyResponse.model_validate(item) for item in items]


@router.post("/{api_key_id}/rotate", response_model=ApiKeyRotateResponse)
def rotate_api_key(
    api_key_id: UUID,
    db: DBSession,
    principal: Annotated[ApiKeyPrincipal, Depends(require_scopes("admin"))],
) -> ApiKeyRotateResponse:
    repo = ApiKeyRepository(db)
    service = ApiKeyService(repo)
    api_key, raw_key = service.rotate(api_key_id)
    db.commit()
    db.refresh(api_key)
    return ApiKeyRotateResponse(api_key=ApiKeyResponse.model_validate(api_key), raw_key=raw_key)


@router.delete("/{api_key_id}", response_model=DeleteResponse)
def delete_api_key(
    api_key_id: UUID,
    db: DBSession,
    principal: Annotated[ApiKeyPrincipal, Depends(require_scopes("admin"))],
) -> DeleteResponse:
    repo = ApiKeyRepository(db)
    service = ApiKeyService(repo)
    service.deactivate(api_key_id)
    db.commit()
    return DeleteResponse()
