from fastapi.testclient import TestClient

from app.main import app


def test_health_endpoint_returns_standard_success_payload():
    client = TestClient(app)
    response = client.get("/health")

    assert response.status_code == 200
    payload = response.json()
    assert payload["success"] is True
    assert payload["message"] == "Backend running"
    assert payload["data"]["status"] == "ok"


def test_health_endpoint_allows_frontend_origin():
    client = TestClient(app)
    response = client.get(
        "/health",
        headers={"Origin": "http://localhost:3000"},
    )

    assert response.status_code == 200
    assert response.headers.get("access-control-allow-origin") == "http://localhost:3000"
