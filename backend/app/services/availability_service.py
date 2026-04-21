from datetime import datetime, timedelta
from uuid import UUID
from zoneinfo import ZoneInfo

from app.core.errors import APIError
from app.domain.enums import AvailabilityExceptionType
from app.domain.models import AvailabilityException, AvailabilityRule
from app.observability.metrics import availability_search_seconds
from app.repositories.availability_repository import AvailabilityRepository
from app.repositories.booking_repository import BookingRepository
from app.services.intervals import Interval, merge_intervals, subtract_many


class AvailabilityService:
    def __init__(
        self,
        availability_repo: AvailabilityRepository,
        booking_repo: BookingRepository,
    ) -> None:
        self.availability_repo = availability_repo
        self.booking_repo = booking_repo

    def replace_rules(self, calendar_id: UUID, rules_payload: list[object]) -> list[AvailabilityRule]:
        rules = [
            AvailabilityRule(
                calendar_id=calendar_id,
                weekday=item.weekday,
                start_local_time=item.start_local_time,
                end_local_time=item.end_local_time,
                timezone=item.timezone,
                effective_start=item.effective_start,
                effective_end=item.effective_end,
            )
            for item in rules_payload
        ]
        return self.availability_repo.replace_rules(calendar_id, rules)

    def replace_exceptions(self, calendar_id: UUID, exceptions_payload: list[object]) -> list[AvailabilityException]:
        exceptions = [
            AvailabilityException(
                calendar_id=calendar_id,
                start_at=item.start_at,
                end_at=item.end_at,
                timezone=item.timezone,
                exception_type=item.exception_type,
                reason=item.reason,
            )
            for item in exceptions_payload
        ]
        return self.availability_repo.replace_exceptions(calendar_id, exceptions)

    def search_slots(
        self,
        *,
        calendar_id: UUID,
        range_start: datetime,
        range_end: datetime,
        duration_mins: int,
        timezone: str,
        granularity_mins: int,
    ) -> list[Interval]:
        if range_end <= range_start:
            raise APIError(422, "invalid_window", "`to` must be after `from`")
        if duration_mins <= 0:
            raise APIError(422, "invalid_duration", "duration_mins must be positive")
        if range_start.tzinfo is None or range_end.tzinfo is None:
            raise APIError(422, "timezone_required", "`from` and `to` must include timezone")

        with availability_search_seconds.time():
            rules = self.availability_repo.list_rules(calendar_id)
            exceptions = self.availability_repo.list_exceptions(calendar_id, range_start, range_end)
            bookings = self.booking_repo.list_in_range(calendar_id, range_start, range_end)

            base = self._expand_rules(rules, range_start, range_end)
            adjusted = self._apply_exceptions(base, exceptions)
            busy = [(b.start_at, b.end_at) for b in bookings]
            free = subtract_many(adjusted, busy)
            return self._to_slots(free, duration_mins, granularity_mins, timezone)

    def _expand_rules(
        self,
        rules: list[AvailabilityRule],
        range_start: datetime,
        range_end: datetime,
    ) -> list[Interval]:
        intervals: list[Interval] = []
        for rule in rules:
            tz = ZoneInfo(rule.timezone)
            cursor = range_start.astimezone(tz).date()
            final_date = range_end.astimezone(tz).date()
            while cursor <= final_date:
                if cursor.weekday() != rule.weekday:
                    cursor += timedelta(days=1)
                    continue
                if cursor < rule.effective_start:
                    cursor += timedelta(days=1)
                    continue
                if rule.effective_end and cursor > rule.effective_end:
                    cursor += timedelta(days=1)
                    continue

                start_local = datetime.combine(cursor, rule.start_local_time, tzinfo=tz)
                end_local = datetime.combine(cursor, rule.end_local_time, tzinfo=tz)

                start_utc = start_local.astimezone(ZoneInfo("UTC"))
                end_utc = end_local.astimezone(ZoneInfo("UTC"))
                if end_utc > range_start and start_utc < range_end:
                    intervals.append((max(start_utc, range_start), min(end_utc, range_end)))

                cursor += timedelta(days=1)
        return merge_intervals(intervals)

    def _apply_exceptions(
        self,
        base: list[Interval],
        exceptions: list[AvailabilityException],
    ) -> list[Interval]:
        blackout = []
        override = []
        for item in exceptions:
            interval = (item.start_at, item.end_at)
            if item.exception_type == AvailabilityExceptionType.override.value:
                override.append(interval)
            else:
                blackout.append(interval)

        slots = subtract_many(base, blackout)
        slots.extend(override)
        return merge_intervals(slots)

    def _to_slots(
        self,
        intervals: list[Interval],
        duration_mins: int,
        granularity_mins: int,
        timezone: str,
    ) -> list[Interval]:
        tz = ZoneInfo(timezone)
        slot_delta = timedelta(minutes=duration_mins)
        step_delta = timedelta(minutes=granularity_mins)

        slots: list[Interval] = []
        for start, end in intervals:
            pointer = start
            while pointer + slot_delta <= end:
                slots.append((pointer.astimezone(tz), (pointer + slot_delta).astimezone(tz)))
                pointer += step_delta

        return slots
