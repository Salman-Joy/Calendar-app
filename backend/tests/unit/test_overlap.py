import pytest

from app.errors import ApiError
from app.services.slot_service import create_manual_slot
from tests.helpers import make_payload


def test_overlap_rejected_for_same_bed(app):
    with app.app_context():
        create_manual_slot(make_payload(source_event_id=None, notes="first"))

        with pytest.raises(ApiError) as exc:
            create_manual_slot(
                make_payload(
                    source_event_id=None,
                    notes="second",
                    start_time="2026-04-20T11:00:00",
                    end_time="2026-04-20T13:00:00",
                )
            )

        assert exc.value.status_code == 409
        assert exc.value.code == "SLOT_CONFLICT"
