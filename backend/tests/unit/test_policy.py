from datetime import UTC, datetime, timedelta

import pytest

from app.core.errors import APIError
from app.policies.policy_engine import BookingPolicy


def test_policy_rejects_non_aligned_duration() -> None:
    policy = BookingPolicy()
    start = datetime.now(UTC) + timedelta(hours=1)
    end = start + timedelta(minutes=17)

    with pytest.raises(APIError) as exc:
        policy.validate_create_window(start, end)

    assert exc.value.code == "invalid_granularity"


def test_policy_rejects_missing_timezone() -> None:
    policy = BookingPolicy()
    start = datetime.utcnow()
    end = start + timedelta(minutes=30)

    with pytest.raises(APIError) as exc:
        policy.validate_create_window(start, end)

    assert exc.value.code == "timezone_required"
