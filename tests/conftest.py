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


def login(client: TestClient, name: str) -> dict[str, str]:
    response = client.post("/login", json={"client": name})
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['token']}"}


def ticket_body(client_name="cliente-a", **overrides):
    body = {
        "client": client_name,
        "category": "Abierto",
        "priority": "Alta",
        "description": "pantalla en negro",
    }
    body.update(overrides)
    return body
