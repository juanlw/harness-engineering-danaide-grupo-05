import uuid
from datetime import datetime, timedelta, timezone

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
}


def create_owned_ticket(client, owner="cliente-a"):
    headers = login(client, owner, role="client")
    response = client.post("/tickets", json=ticket_body(), headers=headers)
    assert response.status_code == 201, response.text
    return response.json(), headers


def test_r1_agent_assigns_ticket_to_identified_agent(client):
    created, _ = create_owned_ticket(client)
    agent = login(client, "agente-1", role="agent")

    response = client.post(
        f"/tickets/{created['id']}/assign",
        json={"assignee": "agente-2"},
        headers=agent,
    )

    assert response.status_code == 200
    body = response.json()
    assert set(body) >= TICKET_FIELDS
    assert body["id"] == created["id"]
    assert body["assignee"] == "agente-2"


def test_r2_assign_sets_status_en_proceso(client):
    created, _ = create_owned_ticket(client)
    agent = login(client, "agente-1", role="agent")

    response = client.post(
        f"/tickets/{created['id']}/assign",
        json={"assignee": "agente-1"},
        headers=agent,
    )

    assert response.status_code == 200
    assert response.json()["status"] == "en proceso"


def test_r3_non_agent_cannot_assign(client):
    created, owner = create_owned_ticket(client)

    response = client.post(
        f"/tickets/{created['id']}/assign",
        json={"assignee": "agente-1"},
        headers=owner,
    )

    assert response.status_code == 400
    refreshed = client.get(f"/tickets/{created['id']}", headers=owner).json()
    assert refreshed["assignee"] is None
    assert refreshed["status"] == "abierto"


def test_r4_assign_unknown_ticket_returns_404(client):
    agent = login(client, "agente-1", role="agent")

    response = client.post(
        f"/tickets/{uuid.uuid4()}/assign",
        json={"assignee": "agente-1"},
        headers=agent,
    )

    assert response.status_code == 404
    assert response.json() == {"detail": "el ticket no existe"}


def test_r5_assigned_agent_creates_response(client):
    created, _ = create_owned_ticket(client)
    agent = login(client, "agente-1", role="agent")
    client.post(
        f"/tickets/{created['id']}/assign",
        json={"assignee": "agente-1"},
        headers=agent,
    )

    response = client.post(
        f"/tickets/{created['id']}/responses",
        json={"text": "reiniciá el equipo"},
        headers=agent,
    )

    assert response.status_code == 201
    body = response.json()
    assert body["author"] == "agente-1"
    assert body["text"] == "reiniciá el equipo"
    assert body["ticket_id"] == created["id"]
    parsed = datetime.strptime(body["created_at"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    assert body["created_at"].endswith("Z")
    assert abs(datetime.now(timezone.utc) - parsed) < timedelta(minutes=2)


def test_r6_responses_are_returned_oldest_first(client):
    created, owner = create_owned_ticket(client)
    agent = login(client, "agente-1", role="agent")
    client.post(
        f"/tickets/{created['id']}/assign",
        json={"assignee": "agente-1"},
        headers=agent,
    )
    first = client.post(
        f"/tickets/{created['id']}/responses",
        json={"text": "primera"},
        headers=agent,
    ).json()
    second = client.post(
        f"/tickets/{created['id']}/responses",
        json={"text": "segunda"},
        headers=agent,
    ).json()

    listed = client.get(f"/tickets/{created['id']}", headers=owner).json()["responses"]

    assert [item["id"] for item in listed] == [first["id"], second["id"]]
    assert [item["text"] for item in listed] == ["primera", "segunda"]


def test_r7_unassigned_ticket_cannot_be_answered(client):
    created, _ = create_owned_ticket(client)
    agent = login(client, "agente-1", role="agent")

    response = client.post(
        f"/tickets/{created['id']}/responses",
        json={"text": "hola"},
        headers=agent,
    )

    assert response.status_code == 400
    owner = login(client, "cliente-a", role="client")
    assert client.get(f"/tickets/{created['id']}", headers=owner).json()["responses"] == []


def test_r8_other_agent_cannot_respond(client):
    created, _ = create_owned_ticket(client)
    assignee = login(client, "agente-1", role="agent")
    other = login(client, "agente-2", role="agent")
    client.post(
        f"/tickets/{created['id']}/assign",
        json={"assignee": "agente-1"},
        headers=assignee,
    )

    response = client.post(
        f"/tickets/{created['id']}/responses",
        json={"text": "no soy el asignado"},
        headers=other,
    )

    assert response.status_code == 400
    owner = login(client, "cliente-a", role="client")
    assert client.get(f"/tickets/{created['id']}", headers=owner).json()["responses"] == []


def test_r9_client_cannot_assign_or_respond(client):
    created, owner = create_owned_ticket(client)

    assigned = client.post(
        f"/tickets/{created['id']}/assign",
        json={"assignee": "agente-1"},
        headers=owner,
    )
    answered = client.post(
        f"/tickets/{created['id']}/responses",
        json={"text": "soy cliente"},
        headers=owner,
    )

    assert assigned.status_code == 400
    assert answered.status_code == 400
    refreshed = client.get(f"/tickets/{created['id']}", headers=owner).json()
    assert refreshed["assignee"] is None
    assert refreshed["responses"] == []


def test_r10_unauthenticated_assign_respond_and_agent_get_are_rejected(client):
    created, owner = create_owned_ticket(client)
    bad = {"Authorization": "Bearer no-es-un-token"}

    assigned = client.post(
        f"/tickets/{created['id']}/assign",
        json={"assignee": "agente-1"},
    )
    answered = client.post(
        f"/tickets/{created['id']}/responses",
        json={"text": "sin login"},
    )
    missing = client.get(f"/tickets/{created['id']}")
    bad_assign = client.post(
        f"/tickets/{created['id']}/assign",
        json={"assignee": "agente-1"},
        headers=bad,
    )
    bad_respond = client.post(
        f"/tickets/{created['id']}/responses",
        json={"text": "token malo"},
        headers=bad,
    )
    bad_get = client.get(f"/tickets/{created['id']}", headers=bad)

    assert assigned.status_code == 401
    assert answered.status_code == 401
    assert missing.status_code == 401
    assert bad_assign.status_code == 401
    assert bad_respond.status_code == 401
    assert bad_get.status_code == 401
    refreshed = client.get(f"/tickets/{created['id']}", headers=owner).json()
    assert refreshed["assignee"] is None
    assert refreshed["status"] == "abierto"
    assert refreshed["responses"] == []


def test_assign_rejects_already_assigned_ticket(client):
    created, _ = create_owned_ticket(client)
    agent = login(client, "agente-1", role="agent")
    first = client.post(
        f"/tickets/{created['id']}/assign",
        json={"assignee": "agente-1"},
        headers=agent,
    )
    second = client.post(
        f"/tickets/{created['id']}/assign",
        json={"assignee": "agente-2"},
        headers=agent,
    )

    assert first.status_code == 200
    assert second.status_code == 400
    assert client.get(f"/tickets/{created['id']}", headers=agent).json()["assignee"] == "agente-1"


def test_r11_invalid_response_text_is_rejected(client):
    created, _ = create_owned_ticket(client)
    agent = login(client, "agente-1", role="agent")
    client.post(
        f"/tickets/{created['id']}/assign",
        json={"assignee": "agente-1"},
        headers=agent,
    )

    missing = client.post(f"/tickets/{created['id']}/responses", json={}, headers=agent)
    empty = client.post(
        f"/tickets/{created['id']}/responses",
        json={"text": ""},
        headers=agent,
    )
    too_long = client.post(
        f"/tickets/{created['id']}/responses",
        json={"text": "a" * 101},
        headers=agent,
    )
    accepted = client.post(
        f"/tickets/{created['id']}/responses",
        json={"text": "a" * 100},
        headers=agent,
    )

    assert missing.status_code == 400
    assert empty.status_code == 400
    assert too_long.status_code == 400
    assert accepted.status_code == 201
    owner = login(client, "cliente-a", role="client")
    assert len(client.get(f"/tickets/{created['id']}", headers=owner).json()["responses"]) == 1


def test_r12_client_sees_responses_on_own_ticket(client):
    created, owner = create_owned_ticket(client)
    agent = login(client, "agente-1", role="agent")
    client.post(
        f"/tickets/{created['id']}/assign",
        json={"assignee": "agente-1"},
        headers=agent,
    )
    created_response = client.post(
        f"/tickets/{created['id']}/responses",
        json={"text": "ya lo vimos"},
        headers=agent,
    ).json()

    response = client.get(f"/tickets/{created['id']}", headers=owner)

    assert response.status_code == 200
    body = response.json()
    assert body["responses"] == [created_response]


def test_r13_agent_can_read_any_ticket_by_id(client):
    created, _ = create_owned_ticket(client)
    agent = login(client, "agente-1", role="agent")

    response = client.get(f"/tickets/{created['id']}", headers=agent)

    assert response.status_code == 200
    body = response.json()
    assert body["id"] == created["id"]
    assert body["client"] == "cliente-a"
    assert body["assignee"] is None
    assert body["responses"] == []
