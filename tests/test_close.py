import uuid

from tests.conftest import login, ticket_body

TICKET_FIELDS = {
    "id",
    "client",
    "category",
    "priority",
    "description",
    "status",
    "level",
    "created_at",
    "assignee",
    "first_response_due_at",
    "resolution_due_at",
}


def create_owned_ticket(client, owner="cliente-a", **overrides):
    headers = login(client, owner, role="client")
    response = client.post("/tickets", json=ticket_body(**overrides), headers=headers)
    assert response.status_code == 201, response.text
    return response.json(), headers


def assign_ticket(client, ticket_id, assignee="agente-1"):
    agent = login(client, assignee, role="agent")
    response = client.post(
        f"/tickets/{ticket_id}/assign",
        json={"assignee": assignee},
        headers=agent,
    )
    assert response.status_code == 200, response.text
    return response.json(), agent


def test_r1_owner_or_assignee_closes_in_progress_ticket(client):
    created, owner = create_owned_ticket(client)
    _, assignee = assign_ticket(client, created["id"], assignee="agente-1")

    by_agent = client.post(f"/tickets/{created['id']}/close", headers=assignee)

    assert by_agent.status_code == 200
    body = by_agent.json()
    assert set(body) >= TICKET_FIELDS
    assert body["id"] == created["id"]
    assert body["status"] == "cerrado"
    assert body["assignee"] == "agente-1"

    other, other_owner = create_owned_ticket(client, owner="cliente-b")
    assign_ticket(client, other["id"], assignee="agente-2")
    by_owner = client.post(f"/tickets/{other['id']}/close", headers=other_owner)

    assert by_owner.status_code == 200
    owner_body = by_owner.json()
    assert set(owner_body) >= TICKET_FIELDS
    assert owner_body["id"] == other["id"]
    assert owner_body["status"] == "cerrado"
    assert owner_body["assignee"] == "agente-2"
    assert owner_body["client"] == "cliente-b"


def test_r2_close_does_not_change_category(client):
    created, owner = create_owned_ticket(client, category="En proceso")
    assign_ticket(client, created["id"])

    response = client.post(f"/tickets/{created['id']}/close", headers=owner)

    assert response.status_code == 200
    assert response.json()["category"] == "En proceso"
    assert response.json()["status"] == "cerrado"


def test_r3_unassigned_ticket_cannot_be_closed(client):
    created, owner = create_owned_ticket(client)

    response = client.post(f"/tickets/{created['id']}/close", headers=owner)

    assert response.status_code == 400
    refreshed = client.get(f"/tickets/{created['id']}", headers=owner).json()
    assert refreshed["status"] == "abierto"
    assert refreshed["assignee"] is None


def test_r4_already_closed_ticket_cannot_be_closed_again(client):
    created, owner = create_owned_ticket(client)
    assign_ticket(client, created["id"])
    first = client.post(f"/tickets/{created['id']}/close", headers=owner)
    second = client.post(f"/tickets/{created['id']}/close", headers=owner)

    assert first.status_code == 200
    assert second.status_code == 400
    assert client.get(f"/tickets/{created['id']}", headers=owner).json()["status"] == "cerrado"


def test_r5_non_owner_non_assignee_cannot_close(client):
    created, _ = create_owned_ticket(client)
    assign_ticket(client, created["id"], assignee="agente-1")
    other_client = login(client, "cliente-b", role="client")
    other_agent = login(client, "agente-2", role="agent")

    as_client = client.post(f"/tickets/{created['id']}/close", headers=other_client)
    as_agent = client.post(f"/tickets/{created['id']}/close", headers=other_agent)

    assert as_client.status_code == 400
    assert as_agent.status_code == 400
    owner = login(client, "cliente-a", role="client")
    assert client.get(f"/tickets/{created['id']}", headers=owner).json()["status"] == "en proceso"


def test_r6_close_unknown_ticket_returns_404(client):
    agent = login(client, "agente-1", role="agent")

    response = client.post(f"/tickets/{uuid.uuid4()}/close", headers=agent)

    assert response.status_code == 404
    assert response.json() == {"detail": "el ticket no existe"}


def test_r7_unauthenticated_close_is_rejected(client):
    created, owner = create_owned_ticket(client)
    assign_ticket(client, created["id"])
    bad = {"Authorization": "Bearer no-es-un-token"}

    missing = client.post(f"/tickets/{created['id']}/close")
    invalid = client.post(f"/tickets/{created['id']}/close", headers=bad)

    assert missing.status_code == 401
    assert invalid.status_code == 401
    assert client.get(f"/tickets/{created['id']}", headers=owner).json()["status"] == "en proceso"


def test_r8_closed_ticket_cannot_be_assigned(client):
    created, owner = create_owned_ticket(client)
    assign_ticket(client, created["id"], assignee="agente-1")
    client.post(f"/tickets/{created['id']}/close", headers=owner)
    agent = login(client, "agente-2", role="agent")

    response = client.post(
        f"/tickets/{created['id']}/assign",
        json={"assignee": "agente-2"},
        headers=agent,
    )

    assert response.status_code == 400
    assert response.json() == {"detail": "el ticket está cerrado"}
    refreshed = client.get(f"/tickets/{created['id']}", headers=owner).json()
    assert refreshed["status"] == "cerrado"
    assert refreshed["assignee"] == "agente-1"


def test_r9_closed_ticket_cannot_be_answered(client):
    created, owner = create_owned_ticket(client)
    _, assignee = assign_ticket(client, created["id"], assignee="agente-1")
    client.post(f"/tickets/{created['id']}/close", headers=owner)

    response = client.post(
        f"/tickets/{created['id']}/responses",
        json={"text": "después del cierre"},
        headers=assignee,
    )

    assert response.status_code == 400
    refreshed = client.get(f"/tickets/{created['id']}", headers=owner).json()
    assert refreshed["status"] == "cerrado"
    assert refreshed["responses"] == []
