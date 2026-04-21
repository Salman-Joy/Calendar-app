from datetime import UTC, datetime

from app.services.intervals import merge_intervals, subtract_many


def dt(hour: int, minute: int = 0) -> datetime:
    return datetime(2026, 4, 20, hour, minute, tzinfo=UTC)


def test_merge_intervals_merges_overlaps() -> None:
    merged = merge_intervals([(dt(9), dt(10)), (dt(9, 30), dt(11)), (dt(12), dt(13))])
    assert merged == [(dt(9), dt(11)), (dt(12), dt(13))]


def test_subtract_many_splits_availability() -> None:
    available = [(dt(9), dt(12))]
    blocked = [(dt(9, 30), dt(10)), (dt(11), dt(11, 30))]
    slots = subtract_many(available, blocked)
    assert slots == [(dt(9), dt(9, 30)), (dt(10), dt(11)), (dt(11, 30), dt(12))]
