from datetime import datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Header, Query, status
from sqlalchemy.exc import IntegrityError

from app.api.deps import DBSession, require_scopes
from app.core.errors import APIError
from app.core.security import ApiKeyPrincipal
from app.repositories.audit_repository import AuditRepository
from app.repositories.booking_repository import BookingRepository
from app.repositories.calendar_repository import CalendarRepository
from app.repositories.idempotency_repository import IdempotencyRepository
from app.repositories.series_repository import SeriesRepository
from app.schemas.bookings import (
    BookingActionResponse,
    BookingCreateRequest,
    BookingListResponse,
    BookingResponse,
    BookingUpdateRequest,
)
from app.services.audit_service import AuditService
from app.services.booking_service import BookingService
from app.policies.policy_engine import BookingPolicy

router = APIRouter(prefix="/bookings", tags=["bookings"])


@router.post("", response_model=BookingActionResponse, status_code=status.HTTP_201_CREATED)
def create_booking(
    payload: BookingCreateRequest,
    db: DBSession,
    principal: Annotated[ApiKeyPrincipal, Depends(require_scopes("booking:write"))],
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
) -> BookingActionResponse:
    service = BookingService(
        booking_repo=BookingRepository(db),
        calendar_repo=CalendarRepository(db),
        idempotency_repo=IdempotencyRepository(db),
        series_repo=SeriesRepository(db),
        audit_service=AuditService(AuditRepository(db)),
        policy=BookingPolicy(),
    )
    booking = service.create_booking(payload, principal, idempotency_key or "")
    db.commit()
    db.refresh(booking)
    return BookingActionResponse(booking=BookingResponse.model_validate(booking))


@router.get("", response_model=BookingListResponse)
def list_bookings(
    calendar_id: UUID,
    db: DBSession,
    principal: Annotated[ApiKeyPrincipal, Depends(require_scopes("calendar:read"))],
    from_: datetime = Query(alias="from"),
    to: datetime = Query(alias="to"),
) -> BookingListResponse:
    bookings = BookingRepository(db).list_in_range(calendar_id, from_, to)
    return BookingListResponse(items=[BookingResponse.model_validate(item) for item in bookings])


@router.patch("/{booking_id}", response_model=BookingActionResponse)
def update_booking(
    booking_id: UUID,
    payload: BookingUpdateRequest,
    db: DBSession,
    principal: Annotated[ApiKeyPrincipal, Depends(require_scopes("booking:write"))],
) -> BookingActionResponse:
    service = BookingService(
        booking_repo=BookingRepository(db),
        calendar_repo=CalendarRepository(db),
        idempotency_repo=IdempotencyRepository(db),
        series_repo=SeriesRepository(db),
        audit_service=AuditService(AuditRepository(db)),
        policy=BookingPolicy(),
    )
    booking = service.update_booking(booking_id, payload, principal)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise APIError(409, "booking_conflict", "Requested slot overlaps an existing booking") from exc
    db.refresh(booking)
    return BookingActionResponse(booking=BookingResponse.model_validate(booking))


@router.post("/{booking_id}/cancel", response_model=BookingActionResponse)
def cancel_booking(
    booking_id: UUID,
    db: DBSession,
    principal: Annotated[ApiKeyPrincipal, Depends(require_scopes("booking:write"))],
) -> BookingActionResponse:
    service = BookingService(
        booking_repo=BookingRepository(db),
        calendar_repo=CalendarRepository(db),
        idempotency_repo=IdempotencyRepository(db),
        series_repo=SeriesRepository(db),
        audit_service=AuditService(AuditRepository(db)),
        policy=BookingPolicy(),
    )
    booking = service.cancel_booking(booking_id, principal)
    db.commit()
    db.refresh(booking)
    return BookingActionResponse(booking=BookingResponse.model_validate(booking))
