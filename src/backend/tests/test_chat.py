from fastapi.testclient import TestClient

from app.main import app


def test_chat_endpoint_returns_structured_response():
    client = TestClient(app)
    response = client.post("/chat", json={"message": "Hello"})

    assert response.status_code == 200
    payload = response.json()
    assert payload["success"] is True
    assert "response" in payload
