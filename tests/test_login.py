from tests.conftest import login


def test_login_requires_a_client_name(client):
    response = client.post("/login", json={})

    assert response.status_code == 400
    assert response.json()["missing"] == ["client"]


def test_bad_token_is_rejected(client):
    response = client.get("/tickets", headers={"Authorization": "Bearer no-es-un-token"})

    assert response.status_code == 401
