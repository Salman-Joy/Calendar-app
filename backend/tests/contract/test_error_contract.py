from fastapi.testclient import TestClient

from app.main import app


def test_error_payload_shape_for_missing_api_key() -> None:
    client = TestClient(app)
    response = client.get("/v1/calendars")
    assert response.status_code == 401

    body = response.json()
    assert "error" in body
    assert body["error"]["code"] == "api_key_required"
    assert "message" in body["error"]
    assert "details" in body["error"]
