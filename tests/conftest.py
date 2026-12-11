import pytest
from fastapi.testclient import TestClient

from app.db import truncate_tickets
from app.main import app


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture(autouse=True)
def empty_tickets(client):
    truncate_tickets()
    yield


def login(client: TestClient, name: str, role: str = "client") -> dict[str, str]:
    response = client.post("/login", json={"client": name, "role": role})
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['token']}"}


def ticket_body(**overrides):
    body = {
        "category": "Abierto",
        "priority": "Alta",
        "description": "pantalla en negro",
    }
    body.update(overrides)
    return body
