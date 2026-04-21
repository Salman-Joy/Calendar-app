from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, status

from app.api.deps import DBSession, require_scopes
from app.core.security import ApiKeyPrincipal
from app.repositories.calendar_repository import CalendarRepository
from app.schemas.calendars import CalendarCreateRequest, CalendarResponse, CalendarUpdateRequest
from app.services.calendar_service import CalendarService

router = APIRouter(prefix="/calendars", tags=["calendars"])


@router.post("", response_model=CalendarResponse, status_code=status.HTTP_201_CREATED)
def create_calendar(
    payload: CalendarCreateRequest,
    db: DBSession,
    principal: Annotated[ApiKeyPrincipal, Depends(require_scopes("calendar:write"))],
) -> CalendarResponse:
    service = CalendarService(CalendarRepository(db))
    calendar = service.create(name=payload.name, description=payload.description, timezone=payload.timezone)
    db.commit()
    db.refresh(calendar)
    return CalendarResponse.model_validate(calendar)


@router.get("", response_model=list[CalendarResponse])
def list_calendars(
    db: DBSession,
    principal: Annotated[ApiKeyPrincipal, Depends(require_scopes("calendar:read"))],
) -> list[CalendarResponse]:
    service = CalendarService(CalendarRepository(db))
    calendars = service.list()
    return [CalendarResponse.model_validate(item) for item in calendars]


@router.patch("/{calendar_id}", response_model=CalendarResponse)
def update_calendar(
    calendar_id: UUID,
    payload: CalendarUpdateRequest,
    db: DBSession,
    principal: Annotated[ApiKeyPrincipal, Depends(require_scopes("calendar:write"))],
) -> CalendarResponse:
    service = CalendarService(CalendarRepository(db))
    calendar = service.update(
        calendar_id,
        name=payload.name,
        description=payload.description,
        timezone=payload.timezone,
        is_active=payload.is_active,
    )
    db.commit()
    db.refresh(calendar)
    return CalendarResponse.model_validate(calendar)
