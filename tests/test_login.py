from tests.conftest import login, ticket_body


def test_login_requires_a_client_name(client):
    response = client.post("/login", json={})

    assert response.status_code == 400
    assert response.json()["missing"] == ["client"]


def test_requests_without_login_are_rejected(client):
    created = client.post("/tickets", json=ticket_body())
    listed = client.get("/tickets")

    assert created.status_code == 401
    assert listed.status_code == 401


def test_bad_token_is_rejected(client):
    response = client.get("/tickets", headers={"Authorization": "Bearer no-es-un-token"})

    assert response.status_code == 401
