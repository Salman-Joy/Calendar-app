from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

ApiScope = Literal["calendar:read", "calendar:write", "booking:write", "admin"]


class ApiKeyCreateRequest(BaseModel):
    name: str = Field(min_length=3, max_length=120)
    scopes: list[ApiScope]
    expires_at: datetime | None = None


class ApiKeyResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    key_prefix: str
    scopes: list[str]
    is_active: bool
    expires_at: datetime | None
    created_at: datetime
    last_used_at: datetime | None


class ApiKeyCreateResponse(BaseModel):
    api_key: ApiKeyResponse
    raw_key: str


class ApiKeyRotateResponse(BaseModel):
    api_key: ApiKeyResponse
    raw_key: str
