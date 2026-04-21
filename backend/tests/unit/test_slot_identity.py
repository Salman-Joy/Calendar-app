from app.services.slot_service import create_slots, update_integration_slot
from tests.helpers import make_payload


def test_update_prefers_source_event_id(app):
    with app.app_context():
        create_slots([make_payload(source_event_id="src-stable-1")], origin="integration", source="integration_api")

        updated = update_integration_slot({"source_event_id": "src-stable-1", "status": "in-progress"})

        assert updated["status"] == "in-progress"


def test_update_falls_back_to_composite_identity(app):
    with app.app_context():
        create_slots([make_payload(source_event_id=None)], origin="integration", source="integration_api")

        updated = update_integration_slot(
            {
                "patient_id": 2,
                "bed_id": 2,
                "protocol_id": 7,
                "cycle_number": 1,
                "day_number": 1,
                "start_time": "2026-04-20T10:00:00",
                "notes": "patched-via-composite",
            }
        )

        assert updated["notes"] == "patched-via-composite"
