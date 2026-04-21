from app.time_utils import all_day_bounds, parse_datetime, to_utc_bdt


def test_parse_naive_datetime_as_bdt():
    dt = parse_datetime("2026-04-21T10:30:00", "start_time")
    assert dt.utcoffset().total_seconds() == 6 * 3600


def test_offset_datetime_is_normalized_to_bdt_and_utc():
    dt = parse_datetime("2026-04-21T10:30:00+00:00", "start_time")
    utc_dt, bdt_dt = to_utc_bdt(dt)

    assert utc_dt.hour == 10
    assert bdt_dt.hour == 16


def test_all_day_bounds_uses_end_exclusive():
    start_dt, end_dt = all_day_bounds(
        start_date=parse_datetime("2026-04-21T00:00:00", "x").date(),
        end_date=parse_datetime("2026-04-22T00:00:00", "y").date(),
    )

    assert start_dt.isoformat() == "2026-04-21T00:00:00+06:00"
    assert end_dt.isoformat() == "2026-04-23T00:00:00+06:00"
