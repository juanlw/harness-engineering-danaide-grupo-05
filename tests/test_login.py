def test_login_requires_a_client_name(client):
    response = client.post("/login", json={})

    assert response.status_code == 400
    assert response.json()["missing"] == ["client"]
