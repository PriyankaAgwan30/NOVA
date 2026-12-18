import pytest

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.core.backend_auth import configure_backend_auth


TOKEN = "a" * 64


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("NOVA_DESKTOP_MODE", "1")
    monkeypatch.setenv("NOVA_BACKEND_TOKEN", TOKEN)

    app = FastAPI()

    @app.get("/private")
    def private():
        return {"success": True}

    @app.get("/health")
    def health():
        return {"status": "ok"}

    configure_backend_auth(app)

    return TestClient(
        app,
        base_url="http://127.0.0.1:8000",
    )


def test_missing_token(client):
    assert client.get("/private").status_code == 401


def test_wrong_token(client):
    response = client.get(
        "/private",
        headers={"X-Nova-Backend-Token": "wrong"},
    )
    assert response.status_code == 401


def test_valid_token(client):
    response = client.get(
        "/private",
        headers={"X-Nova-Backend-Token": TOKEN},
    )
    assert response.status_code == 200


def test_untrusted_origin(client):
    response = client.get(
        "/private",
        headers={
            "X-Nova-Backend-Token": TOKEN,
            "Origin": "https://example.com",
        },
    )
    assert response.status_code == 403


def test_invalid_host(client):
    response = client.get(
        "/private",
        headers={
            "X-Nova-Backend-Token": TOKEN,
            "Host": "example.com",
        },
    )
    assert response.status_code == 403


def test_no_cache(client):
    response = client.get(
        "/private",
        headers={"X-Nova-Backend-Token": TOKEN},
    )
    assert response.headers["cache-control"] == "no-store"


def test_missing_configuration(monkeypatch):
    monkeypatch.setenv("NOVA_DESKTOP_MODE", "1")
    monkeypatch.delenv("NOVA_BACKEND_TOKEN", raising=False)

    with pytest.raises(RuntimeError):
        configure_backend_auth(FastAPI())



def test_health_requires_token(client):
    response = client.get("/health")
    assert response.status_code == 401


def test_health_accepts_authorized_request(client):
    response = client.get(
        "/health",
        headers={
            "X-Nova-Backend-Token": TOKEN,
            "Origin": "http://127.0.0.1:8000",
        },
    )
    assert response.status_code == 200


def test_health_rejects_null_origin(client):
    response = client.get(
        "/health",
        headers={
            "X-Nova-Backend-Token": TOKEN,
            "Origin": "null",
        },
    )
    assert response.status_code == 403


def test_health_rejects_alternate_host(client):
    response = client.get(
        "/health",
        headers={
            "X-Nova-Backend-Token": TOKEN,
            "Host": "localhost:8000",
        },
    )
    assert response.status_code == 403
