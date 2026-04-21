from datetime import datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query

from app.api.deps import DBSession, require_scopes
from app.core.config import get_settings
from app.core.security import ApiKeyPrincipal
from app.repositories.availability_repository import AvailabilityRepository
from app.repositories.booking_repository import BookingRepository
from app.schemas.availability import (
    AvailabilityExceptionsUpsertRequest,
    AvailabilityRulesUpsertRequest,
    AvailabilitySearchResponse,
    AvailabilitySearchResponseSlot,
)
from app.services.availability_service import AvailabilityService

router = APIRouter(tags=["availability"])
settings = get_settings()


@router.put("/calendars/{calendar_id}/availability/rules", response_model=dict)
def upsert_rules(
    calendar_id: UUID,
    payload: AvailabilityRulesUpsertRequest,
    db: DBSession,
    principal: Annotated[ApiKeyPrincipal, Depends(require_scopes("calendar:write"))],
) -> dict:
    service = AvailabilityService(AvailabilityRepository(db), BookingRepository(db))
    rules = service.replace_rules(calendar_id, payload.rules)
    db.commit()
    return {"count": len(rules)}


@router.put("/calendars/{calendar_id}/availability/exceptions", response_model=dict)
def upsert_exceptions(
    calendar_id: UUID,
    payload: AvailabilityExceptionsUpsertRequest,
    db: DBSession,
    principal: Annotated[ApiKeyPrincipal, Depends(require_scopes("calendar:write"))],
) -> dict:
    service = AvailabilityService(AvailabilityRepository(db), BookingRepository(db))
    exceptions = service.replace_exceptions(calendar_id, payload.exceptions)
    db.commit()
    return {"count": len(exceptions)}


@router.get("/availability/search", response_model=AvailabilitySearchResponse)
def search_slots(
    calendar_id: UUID,
    db: DBSession,
    principal: Annotated[ApiKeyPrincipal, Depends(require_scopes("calendar:read"))],
    from_: datetime = Query(alias="from"),
    to: datetime = Query(alias="to"),
    duration_mins: int = Query(default=30, ge=15, le=1440),
    timezone: str = Query(default="UTC"),
) -> AvailabilitySearchResponse:
    service = AvailabilityService(AvailabilityRepository(db), BookingRepository(db))
    slots = service.search_slots(
        calendar_id=calendar_id,
        range_start=from_,
        range_end=to,
        duration_mins=duration_mins,
        timezone=timezone,
        granularity_mins=settings.booking_granularity_minutes,
    )
    return AvailabilitySearchResponse(
        calendar_id=calendar_id,
        slots=[AvailabilitySearchResponseSlot(start_at=start, end_at=end, timezone=timezone) for start, end in slots],
    )
