from datetime import timedelta
from uuid import UUID

from psycopg.types.range import Range

from app.core.errors import APIError
from app.core.security import ApiKeyPrincipal
from app.domain.enums import RecurrenceExceptionAction
from app.domain.models import RecurrenceException
from app.repositories.booking_repository import BookingRepository
from app.repositories.series_repository import SeriesRepository
from app.services.audit_service import AuditService


class SeriesService:
    def __init__(
        self,
        series_repo: SeriesRepository,
        booking_repo: BookingRepository,
        audit_service: AuditService,
    ) -> None:
        self.series_repo = series_repo
        self.booking_repo = booking_repo
        self.audit_service = audit_service

    def patch_series(self, series_id: UUID, payload, principal: ApiKeyPrincipal) -> list[UUID]:
        series = self.series_repo.get(series_id)
        if not series:
            raise APIError(404, "series_not_found", "Series not found")

        bookings = self.booking_repo.list_series(series_id)
        if payload.scope in {"single", "future"} and payload.occurrence_start_at is None:
            raise APIError(422, "occurrence_required", "occurrence_start_at is required for this scope")

        target = self._filter_scope(bookings, payload.scope, payload.occurrence_start_at)
        if not target:
            raise APIError(404, "series_occurrence_not_found", "No matching bookings for requested scope")

        affected: list[UUID] = []
        for booking in target:
            if payload.action == "cancel":
                booking.status = "canceled"
                action = RecurrenceExceptionAction.canceled.value
            elif payload.action == "reschedule":
                start_shift = timedelta(minutes=payload.start_shift_minutes or 0)
                end_shift = timedelta(minutes=payload.end_shift_minutes or payload.start_shift_minutes or 0)
                booking.start_at = booking.start_at + start_shift
                booking.end_at = booking.end_at + end_shift
                booking.booking_window = Range(booking.start_at, booking.end_at, bounds="[)")
                action = RecurrenceExceptionAction.modified.value
            elif payload.action == "update_title":
                if not payload.title:
                    raise APIError(422, "title_required", "title is required for update_title action")
                booking.title = payload.title
                action = RecurrenceExceptionAction.modified.value
            else:
                raise APIError(422, "unsupported_action", "Unsupported series action")

            booking.version += 1
            affected.append(booking.id)

            if booking.occurrence_start_at:
                self.series_repo.add_exception(
                    RecurrenceException(
                        series_id=series_id,
                        original_start_at=booking.occurrence_start_at,
                        action=action,
                        override_booking_id=booking.id,
                    )
                )

        self.audit_service.record(
            principal,
            "series.patched",
            "recurrence_series",
            str(series_id),
            {"scope": payload.scope, "action": payload.action, "affected_count": len(affected)},
        )

        return affected

    @staticmethod
    def _filter_scope(bookings: list[object], scope: str, occurrence_start_at) -> list[object]:
        if scope == "all":
            return bookings
        if scope == "single":
            return [item for item in bookings if item.occurrence_start_at == occurrence_start_at]
        if scope == "future":
            return [item for item in bookings if item.occurrence_start_at and item.occurrence_start_at >= occurrence_start_at]
        return []
