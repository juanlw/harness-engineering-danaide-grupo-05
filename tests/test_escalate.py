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


def create_owned_ticket(client, owner="cliente-a"):
    headers = login(client, owner, role="client")
    response = client.post("/tickets", json=ticket_body(), headers=headers)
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


def test_r1_assignee_escalates_one_level_at_a_time(client):
    created, _ = create_owned_ticket(client)
    _, assignee = assign_ticket(client, created["id"])

    first = client.post(f"/tickets/{created['id']}/escalate", headers=assignee)
    second = client.post(f"/tickets/{created['id']}/escalate", headers=assignee)

    assert first.status_code == 200
    body = first.json()
    assert set(body) >= TICKET_FIELDS
    assert body["id"] == created["id"]
    assert body["level"] == 2
    assert body["assignee"] == "agente-1"
    assert second.status_code == 200
    assert second.json()["level"] == 3


def test_r2_escalate_does_not_change_status(client):
    created, owner = create_owned_ticket(client)
    _, assignee = assign_ticket(client, created["id"])

    response = client.post(f"/tickets/{created['id']}/escalate", headers=assignee)

    assert response.status_code == 200
    assert response.json()["status"] == "en proceso"
    assert response.json()["level"] == 2
    refreshed = client.get(f"/tickets/{created['id']}", headers=owner).json()
    assert refreshed["status"] == "en proceso"
    assert refreshed["level"] == 2


def test_r3_level_three_cannot_be_escalated(client):
    created, owner = create_owned_ticket(client)
    _, assignee = assign_ticket(client, created["id"])
    assert client.post(f"/tickets/{created['id']}/escalate", headers=assignee).status_code == 200
    assert client.post(f"/tickets/{created['id']}/escalate", headers=assignee).status_code == 200

    response = client.post(f"/tickets/{created['id']}/escalate", headers=assignee)

    assert response.status_code == 400
    assert client.get(f"/tickets/{created['id']}", headers=owner).json()["level"] == 3


def test_r4_closed_ticket_cannot_be_escalated(client):
    created, owner = create_owned_ticket(client)
    _, assignee = assign_ticket(client, created["id"])
    closed = client.post(f"/tickets/{created['id']}/close", headers=assignee)
    assert closed.status_code == 200

    response = client.post(f"/tickets/{created['id']}/escalate", headers=assignee)

    assert response.status_code == 400
    refreshed = client.get(f"/tickets/{created['id']}", headers=owner).json()
    assert refreshed["status"] == "cerrado"
    assert refreshed["level"] == 1


def test_r5_non_assignee_cannot_escalate(client):
    created, owner = create_owned_ticket(client)
    assign_ticket(client, created["id"], assignee="agente-1")
    other_agent = login(client, "agente-2", role="agent")
    other_client = login(client, "cliente-b", role="client")
    unassigned, unassigned_owner = create_owned_ticket(client, owner="cliente-c")
    stranger = login(client, "agente-3", role="agent")

    as_agent = client.post(f"/tickets/{created['id']}/escalate", headers=other_agent)
    as_client = client.post(f"/tickets/{created['id']}/escalate", headers=owner)
    as_other_client = client.post(f"/tickets/{created['id']}/escalate", headers=other_client)
    as_unassigned = client.post(f"/tickets/{unassigned['id']}/escalate", headers=stranger)

    assert as_agent.status_code == 400
    assert as_client.status_code == 400
    assert as_other_client.status_code == 400
    assert as_unassigned.status_code == 400
    assert client.get(f"/tickets/{created['id']}", headers=owner).json()["level"] == 1
    assert client.get(f"/tickets/{unassigned['id']}", headers=unassigned_owner).json()["level"] == 1


def test_r6_escalate_unknown_ticket_returns_404(client):
    created, owner = create_owned_ticket(client)
    _, assignee = assign_ticket(client, created["id"])
    before = client.get(f"/tickets/{created['id']}", headers=owner).json()
    agent = login(client, "agente-1", role="agent")

    response = client.post(f"/tickets/{uuid.uuid4()}/escalate", headers=agent)

    assert response.status_code == 404
    assert response.json() == {"detail": "el ticket no existe"}
    after = client.get(f"/tickets/{created['id']}", headers=assignee).json()
    assert after["level"] == before["level"] == 1
    assert after["status"] == before["status"]
    assert after["assignee"] == before["assignee"]


def test_r7_unauthenticated_escalate_is_rejected(client):
    created, owner = create_owned_ticket(client)
    assign_ticket(client, created["id"])
    bad = {"Authorization": "Bearer no-es-un-token"}

    missing = client.post(f"/tickets/{created['id']}/escalate")
    invalid = client.post(f"/tickets/{created['id']}/escalate", headers=bad)

    assert missing.status_code == 401
    assert invalid.status_code == 401
    refreshed = client.get(f"/tickets/{created['id']}", headers=owner).json()
    assert refreshed["level"] == 1
    assert refreshed["status"] == "en proceso"
