from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_api_online():
    response = client.get("/")

    assert response.status_code == 200
    assert response.json()["status"] == "online"


def test_database_connection():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["database"] == "connected"