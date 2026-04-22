from tests.helpers import make_payload


API_KEY_HEADER = {"X-API-Key": "test-api-key"}


def test_integration_create_requires_api_key(client):
    response = client.post("/api/v1/calender/integration/slots", json=make_payload())
    assert response.status_code == 401


def test_single_and_bulk_create(client):
    single = client.post("/api/v1/calender/integration/slots", json=make_payload(source_event_id="src-single"), headers=API_KEY_HEADER)
    assert single.status_code == 201
    assert single.json["count"] == 1

    bulk = client.post(
        "/api/v1/calender/integration/slots",
        json=[
            make_payload(source_event_id="src-bulk-1", start_time="2026-04-21T10:00:00", end_time="2026-04-21T11:00:00"),
            make_payload(
                source_event_id="src-bulk-2",
                bed={"id": 9, "label": "BED-09"},
                start_time="2026-04-21T11:30:00",
                end_time="2026-04-21T12:00:00",
            ),
        ],
        headers=API_KEY_HEADER,
    )
    assert bulk.status_code == 201
    assert bulk.json["count"] == 2


def test_manual_create_update_cancel(client):
    created = client.post("/api/v1/calender/manual/slots", json=make_payload(source_event_id=None, bed={"id": 4, "label": "BED-04"}))
    assert created.status_code == 201

    event_id = created.json["item"]["event_id"]

    updated = client.patch(f"/api/v1/calender/manual/slots/{event_id}", json={"notes": "edited-manually"})
    assert updated.status_code == 200
    assert updated.json["item"]["notes"] == "edited-manually"

    cancelled = client.post(f"/api/v1/calender/manual/slots/{event_id}/cancel")
    assert cancelled.status_code == 200
    assert cancelled.json["item"]["is_cancelled"] is True


def test_conflict_rejected(client):
    first = client.post(
        "/api/v1/calender/integration/slots",
        json=make_payload(source_event_id="src-c1"),
        headers=API_KEY_HEADER,
    )
    assert first.status_code == 201

    conflict = client.post(
        "/api/v1/calender/integration/slots",
        json=make_payload(
            source_event_id="src-c2",
            start_time="2026-04-20T11:00:00",
            end_time="2026-04-20T13:00:00",
        ),
        headers=API_KEY_HEADER,
    )

    assert conflict.status_code == 409


def test_cancelled_slot_no_longer_blocks_overlap(client):
    created = client.post(
        "/api/v1/calender/integration/slots",
        json=make_payload(source_event_id="src-cancel-1"),
        headers=API_KEY_HEADER,
    )
    assert created.status_code == 201

    cancel = client.post(
        "/api/v1/calender/integration/slots/cancel",
        json={"source_event_id": "src-cancel-1"},
        headers=API_KEY_HEADER,
    )
    assert cancel.status_code == 200

    second = client.post(
        "/api/v1/calender/integration/slots",
        json=make_payload(
            source_event_id="src-cancel-2",
            start_time="2026-04-20T11:00:00",
            end_time="2026-04-20T13:00:00",
        ),
        headers=API_KEY_HEADER,
    )
    assert second.status_code == 201


def test_list_with_filters_and_search(client):
    client.post(
        "/api/v1/calender/integration/slots",
        json=make_payload(source_event_id="src-f-1", patient={"id": 21, "name": "Amina Rahman"}),
        headers=API_KEY_HEADER,
    )
    client.post(
        "/api/v1/calender/integration/slots",
        json=make_payload(
            source_event_id="src-f-2",
            bed={"id": 12, "label": "BED-12"},
            patient={"id": 22, "name": "Karim Uddin"},
            start_time="2026-04-21T14:00:00",
            end_time="2026-04-21T15:00:00",
        ),
        headers=API_KEY_HEADER,
    )

    response = client.get(
        "/api/v1/calender/slots",
        query_string={
            "window_start": "2026-04-19T00:00:00",
            "window_end": "2026-04-22T00:00:00",
            "bed": "BED-12",
            "q": "Karim",
        },
    )

    assert response.status_code == 200
    assert response.json["count"] == 1
    assert response.json["items"][0]["patient"]["label"] == "Karim Uddin"
