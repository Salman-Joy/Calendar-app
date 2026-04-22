from tests.helpers import make_payload


API_KEY_HEADER = {"X-API-Key": "test-api-key"}


def test_error_contract_shape(client):
    response = client.get("/api/v1/calender/slots")
    assert response.status_code == 400
    assert "error" in response.json
    assert set(response.json["error"].keys()).issuperset({"code", "message"})


def test_slot_response_contains_bdt_and_utc_fields(client):
    created = client.post(
        "/api/v1/calender/integration/slots",
        json=make_payload(source_event_id="src-contract-1"),
        headers=API_KEY_HEADER,
    )
    event_id = created.json["items"][0]["event_id"]

    detail = client.get(f"/api/v1/calender/slots/{event_id}")
    assert detail.status_code == 200

    time_payload = detail.json["item"]["time"]
    assert time_payload["start_time_bdt"] is not None
    assert time_payload["start_time_utc"] is not None
    assert time_payload["effective_end_time_bdt"] is not None
    assert time_payload["effective_end_time_utc"] is not None
