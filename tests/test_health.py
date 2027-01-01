from fastapi.testclient import TestClient

from server.api import app

client = TestClient(app)


def test_home_says_hello():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"message": "Hello from OnceOnly"}


def test_health_reports_the_commit(monkeypatch):
    monkeypatch.setenv("COMMIT", "abc123")
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "commit": "abc123"}


def test_health_works_without_a_commit(monkeypatch):
    monkeypatch.delenv("COMMIT", raising=False)
    assert client.get("/health").json()["commit"] == "dev"
