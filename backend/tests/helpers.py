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
