from __future__ import annotations

from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from app.errors import ApiError

BDT = ZoneInfo("Asia/Dhaka")


def utcnow() -> datetime:
    return datetime.now(tz=UTC)


def now_pair() -> tuple[datetime, datetime]:
    now_utc = utcnow()
    return now_utc, now_utc.astimezone(BDT)


def _normalize_iso_string(value: str) -> str:
    value = value.strip()
    if value.endswith("Z"):
        return f"{value[:-1]}+00:00"
    return value


def parse_datetime(value, field_name: str) -> datetime:
    if isinstance(value, datetime):
        dt = value
    elif isinstance(value, str):
        try:
            dt = datetime.fromisoformat(_normalize_iso_string(value))
        except ValueError as exc:
            raise ApiError(400, "VALIDATION_ERROR", f"{field_name} must be a valid ISO datetime") from exc
    else:
        raise ApiError(400, "VALIDATION_ERROR", f"{field_name} must be a datetime string")

    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=BDT)

    return dt


def parse_date_value(value, field_name: str) -> date:
    if isinstance(value, date) and not isinstance(value, datetime):
        return value
    if not isinstance(value, str):
        raise ApiError(400, "VALIDATION_ERROR", f"{field_name} must be a date string")

    try:
        return date.fromisoformat(value)
    except ValueError as exc:
        raise ApiError(400, "VALIDATION_ERROR", f"{field_name} must be YYYY-MM-DD") from exc


def to_utc_bdt(dt: datetime) -> tuple[datetime, datetime]:
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=BDT)
    dt_bdt = dt.astimezone(BDT)
    dt_utc = dt_bdt.astimezone(UTC)
    return dt_utc, dt_bdt


def all_day_bounds(start_date: date, end_date: date) -> tuple[datetime, datetime]:
    if end_date < start_date:
        raise ApiError(400, "VALIDATION_ERROR", "all_day_end_date must be on or after all_day_start_date")

    start_dt = datetime.combine(start_date, time.min, tzinfo=BDT)
    end_exclusive = datetime.combine(end_date + timedelta(days=1), time.min, tzinfo=BDT)
    return start_dt, end_exclusive


def dt_to_iso(dt: datetime | None) -> str | None:
    if dt is None:
        return None
    return dt.isoformat()
