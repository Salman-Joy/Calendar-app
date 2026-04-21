from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.exc import IntegrityError

from app.api.deps import DBSession, require_scopes
from app.core.errors import APIError
from app.core.security import ApiKeyPrincipal
from app.repositories.audit_repository import AuditRepository
from app.repositories.booking_repository import BookingRepository
from app.repositories.series_repository import SeriesRepository
from app.schemas.series import SeriesPatchRequest, SeriesPatchResponse
from app.services.audit_service import AuditService
from app.services.series_service import SeriesService

router = APIRouter(prefix="/series", tags=["series"])


@router.patch("/{series_id}", response_model=SeriesPatchResponse)
def patch_series(
    series_id: UUID,
    payload: SeriesPatchRequest,
    db: DBSession,
    principal: Annotated[ApiKeyPrincipal, Depends(require_scopes("booking:write"))],
) -> SeriesPatchResponse:
    service = SeriesService(
        series_repo=SeriesRepository(db),
        booking_repo=BookingRepository(db),
        audit_service=AuditService(AuditRepository(db)),
    )
    affected = service.patch_series(series_id, payload, principal)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise APIError(409, "booking_conflict", "Series update produced overlapping bookings") from exc
    return SeriesPatchResponse(series_id=series_id, affected_booking_ids=affected)
