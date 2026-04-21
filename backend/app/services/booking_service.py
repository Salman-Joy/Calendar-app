import hashlib
import json
from datetime import UTC, datetime, timedelta
from uuid import UUID

from dateutil import rrule
from psycopg.types.range import Range
from sqlalchemy.exc import IntegrityError

from app.core.config import get_settings
from app.core.errors import APIError
from app.core.security import ApiKeyPrincipal
from app.domain.enums import BookingStatus
from app.domain.models import Booking, RecurrenceSeries
from app.observability.metrics import booking_create_total
from app.policies.policy_engine import BookingPolicy
from app.repositories.booking_repository import BookingRepository
from app.repositories.calendar_repository import CalendarRepository
from app.repositories.idempotency_repository import IdempotencyRepository
from app.repositories.series_repository import SeriesRepository
from app.services.audit_service import AuditService

FREQ_MAP = {
    "daily": rrule.DAILY,
    "weekly": rrule.WEEKLY,
    "monthly": rrule.MONTHLY,
}


class BookingService:
    def __init__(
        self,
        booking_repo: BookingRepository,
        calendar_repo: CalendarRepository,
        idempotency_repo: IdempotencyRepository,
        series_repo: SeriesRepository,
        audit_service: AuditService,
        policy: BookingPolicy,
    ) -> None:
        self.booking_repo = booking_repo
        self.calendar_repo = calendar_repo
        self.idempotency_repo = idempotency_repo
        self.series_repo = series_repo
        self.audit_service = audit_service
        self.policy = policy
        self.settings = get_settings()

    def create_booking(
        self,
        payload,
        principal: ApiKeyPrincipal,
        idempotency_key: str,
    ) -> Booking:
        if not idempotency_key:
            raise APIError(422, "idempotency_required", "Idempotency-Key header is required")

        request_hash = self._hash_payload(payload.model_dump(mode="json"))
        existing = self.idempotency_repo.get(idempotency_key)
        if existing:
            if existing.request_hash != request_hash:
                raise APIError(409, "idempotency_conflict", "Idempotency key already used for different payload")
            if existing.response_body.get("booking"):
                cached = self.booking_repo.get(UUID(existing.response_body["booking"]["id"]))
                if cached:
                    return cached
            raise APIError(existing.response_status, "idempotency_replay", "Request already processed")

        calendar = self.calendar_repo.get(payload.calendar_id)
        if not calendar or not calendar.is_active:
            raise APIError(404, "calendar_not_found", "Calendar not found")

        self.policy.validate_create_window(payload.start_at, payload.end_at)

        self.booking_repo.lock_calendar(payload.calendar_id)

        try:
            created_bookings = self._create_booking_records(payload)
            primary = created_bookings[0]
            body = {
                "booking": {
                    "id": str(primary.id),
                    "series_id": str(primary.series_id) if primary.series_id else None,
                    "created_count": len(created_bookings),
                }
            }
            self.idempotency_repo.create(
                key=idempotency_key,
                request_hash=request_hash,
                response_status=201,
                response_body=body,
            )
            self.audit_service.record(
                principal,
                "booking.created",
                "booking",
                str(primary.id),
                {"count": len(created_bookings), "calendar_id": str(primary.calendar_id)},
            )
            booking_create_total.labels(result="success").inc()
            return primary
        except IntegrityError as exc:
            booking_create_total.labels(result="conflict").inc()
            raise APIError(409, "booking_conflict", "Requested slot overlaps an existing booking") from exc

    def update_booking(self, booking_id: UUID, payload, principal: ApiKeyPrincipal) -> Booking:
        booking = self.booking_repo.get(booking_id)
        if not booking:
            raise APIError(404, "booking_not_found", "Booking not found")

        if payload.version != booking.version:
            raise APIError(409, "version_conflict", "Booking version mismatch")

        self.policy.validate_reschedule_allowed(booking.start_at)

        new_start = payload.start_at or booking.start_at
        new_end = payload.end_at or booking.end_at
        self.policy.validate_create_window(new_start, new_end)

        self.booking_repo.lock_calendar(booking.calendar_id)

        booking.start_at = new_start
        booking.end_at = new_end
        booking.booking_window = Range(new_start, new_end, bounds="[)")
        if payload.title is not None:
            booking.title = payload.title
        if payload.timezone is not None:
            booking.timezone = payload.timezone
        if payload.metadata is not None:
            booking.metadata_json = payload.metadata
        booking.version += 1

        self.audit_service.record(
            principal,
            "booking.updated",
            "booking",
            str(booking.id),
            {"version": booking.version},
        )
        return booking

    def cancel_booking(self, booking_id: UUID, principal: ApiKeyPrincipal) -> Booking:
        booking = self.booking_repo.get(booking_id)
        if not booking:
            raise APIError(404, "booking_not_found", "Booking not found")
        self.policy.validate_cancel_allowed(booking.start_at)

        booking.status = BookingStatus.canceled.value
        booking.version += 1
        self.audit_service.record(principal, "booking.canceled", "booking", str(booking.id), {})
        return booking

    def _create_booking_records(self, payload) -> list[Booking]:
        bookings: list[Booking] = []

        if not payload.recurrence:
            booking = self._build_booking(payload, series_id=None, occurrence_start_at=None)
            self.booking_repo.create(booking)
            bookings.append(booking)
            return bookings

        series = RecurrenceSeries(
            calendar_id=payload.calendar_id,
            timezone=payload.timezone,
            frequency=payload.recurrence.frequency,
            interval=payload.recurrence.interval,
            byweekday=payload.recurrence.byweekday,
            count=payload.recurrence.count,
            until=payload.recurrence.until,
        )
        self.series_repo.create(series)

        duration = payload.end_at - payload.start_at
        generated = self._generate_occurrences(payload)
        for occ_start in generated:
            occ_end = occ_start + duration
            self.policy.validate_create_window(occ_start, occ_end)
            booking = self._build_booking(payload, series_id=series.id, occurrence_start_at=occ_start)
            booking.start_at = occ_start
            booking.end_at = occ_end
            booking.booking_window = Range(occ_start, occ_end, bounds="[)")
            self.booking_repo.create(booking)
            bookings.append(booking)

        if not bookings:
            raise APIError(422, "empty_recurrence", "No recurrence instance generated")
        return bookings

    def _build_booking(self, payload, series_id: UUID | None, occurrence_start_at: datetime | None) -> Booking:
        return Booking(
            calendar_id=payload.calendar_id,
            series_id=series_id,
            occurrence_start_at=occurrence_start_at,
            title=payload.title,
            timezone=payload.timezone,
            is_all_day=payload.is_all_day,
            start_at=payload.start_at,
            end_at=payload.end_at,
            booking_window=Range(payload.start_at, payload.end_at, bounds="[)"),
            guest_name=payload.guest.name,
            guest_email=payload.guest.email,
            policy_version=payload.policy_version,
            metadata_json=payload.metadata,
        )

    def _generate_occurrences(self, payload) -> list[datetime]:
        if not payload.recurrence:
            return [payload.start_at]

        recurrence = payload.recurrence
        freq = FREQ_MAP[recurrence.frequency]
        kwargs = {
            "dtstart": payload.start_at,
            "interval": recurrence.interval,
        }
        if recurrence.byweekday:
            kwargs["byweekday"] = recurrence.byweekday
        if recurrence.count:
            kwargs["count"] = recurrence.count
        elif recurrence.until:
            kwargs["until"] = recurrence.until
        else:
            horizon = datetime.now(UTC) + timedelta(days=self.settings.booking_horizon_days)
            kwargs["until"] = horizon

        return list(rrule.rrule(freq, **kwargs))

    @staticmethod
    def _hash_payload(payload: dict) -> str:
        rendered = json.dumps(payload, sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(rendered.encode("utf-8")).hexdigest()
