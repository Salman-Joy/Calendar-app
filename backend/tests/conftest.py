import pytest

from app import create_app


@pytest.fixture()
def app(monkeypatch):
    monkeypatch.setenv("TESTING", "1")
    monkeypatch.setenv("USE_MONGOMOCK", "1")
    monkeypatch.setenv("CALENDAR_API_KEY", "test-api-key")
    monkeypatch.setenv("MONGO_DB_NAME", "calendar_test")

    flask_app = create_app()
    with flask_app.app_context():
        flask_app.extensions["mongo_db"].slots.delete_many({})
        flask_app.extensions["mongo_db"].slot_audits.delete_many({})
        yield flask_app


@pytest.fixture()
def client(app):
    return app.test_client()


def make_payload(**overrides):
    payload = {
        "source_event_id": "src-100",
        "patient": {"id": 2, "name": "Halima Begum"},
        "bed": {"id": 2, "label": "BED-02"},
        "nurse": {"id": 4, "name": "Nahar Fatema"},
        "doctor": {"id": 3, "name": "Dr. Karim"},
        "protocol": {"id": 7, "name": "Lung Protocol"},
        "start_time": "2026-04-20T10:00:00",
        "end_time": "2026-04-20T12:00:00",
        "cycle_number": 1,
        "day_number": 1,
        "status": "scheduled",
        "notes": "test-note",
        "extra_data": {"tag": "v1"},
    }
    payload.update(overrides)
    return payload
