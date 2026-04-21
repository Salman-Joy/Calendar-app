from datetime import UTC, datetime, timedelta

from app.core.config import get_settings
from app.core.errors import APIError


class BookingPolicy:
    def __init__(self) -> None:
        self.settings = get_settings()

    def validate_create_window(self, start_at: datetime, end_at: datetime) -> None:
        self._ensure_timezone(start_at, "start_at")
        self._ensure_timezone(end_at, "end_at")

        if end_at <= start_at:
            raise APIError(422, "invalid_window", "end_at must be after start_at")

        delta_minutes = int((end_at - start_at).total_seconds() / 60)
        if delta_minutes % self.settings.booking_granularity_minutes != 0:
            raise APIError(
                422,
                "invalid_granularity",
                f"Booking duration must align to {self.settings.booking_granularity_minutes} minute granularity",
            )

        now = datetime.now(UTC)
        if start_at < now + timedelta(minutes=self.settings.booking_lead_time_minutes):
            raise APIError(422, "lead_time_violation", "Booking violates lead time policy")

        if start_at > now + timedelta(days=self.settings.booking_horizon_days):
            raise APIError(422, "horizon_violation", "Booking is outside booking horizon")

    def validate_cancel_allowed(self, start_at: datetime) -> None:
        self._ensure_timezone(start_at, "start_at")
        now = datetime.now(UTC)
        cutoff = start_at - timedelta(minutes=self.settings.booking_cancel_cutoff_minutes)
        if now >= cutoff:
            raise APIError(422, "cancel_cutoff_violation", "Cancellation cutoff passed")

    def validate_reschedule_allowed(self, start_at: datetime) -> None:
        self._ensure_timezone(start_at, "start_at")
        now = datetime.now(UTC)
        cutoff = start_at - timedelta(minutes=self.settings.booking_reschedule_cutoff_minutes)
        if now >= cutoff:
            raise APIError(422, "reschedule_cutoff_violation", "Reschedule cutoff passed")

    @staticmethod
    def _ensure_timezone(value: datetime, field_name: str) -> None:
        if value.tzinfo is None:
            raise APIError(422, "timezone_required", f"{field_name} must include timezone")
