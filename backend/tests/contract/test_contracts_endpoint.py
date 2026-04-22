def test_contracts_endpoint_returns_catalog(client):
    response = client.get("/api/v1/calender/contracts")
    assert response.status_code == 200

    payload = response.json
    assert payload["version"] == "v1"
    assert "time_policy" in payload
    assert "common_types" in payload
    assert "endpoints" in payload

    assert "POST /api/v1/calender/integration/slots" in payload["endpoints"]
    assert "GET /api/v1/calender/slots" in payload["endpoints"]
