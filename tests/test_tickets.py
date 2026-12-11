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


def test_r1_creates_ticket_and_returns_unique_id(client):
    headers = login(client, "cliente-a")
    first = client.post("/tickets", json=ticket_body(priority="Crítica"), headers=headers)
    second = client.post("/tickets", json=ticket_body(description="teclado suelto"), headers=headers)

    assert first.status_code == 201
    assert second.status_code == 201
    created = first.json()
    assert set(created) == TICKET_FIELDS
    assert created["client"] == "cliente-a"
    assert created["category"] == "Abierto"
    assert created["priority"] == "Crítica"
    assert created["description"] == "pantalla en negro"
    assert created["assignee"] is None
    assert uuid.UUID(created["id"]) != uuid.UUID(second.json()["id"])


def test_r2_new_ticket_status_is_abierto(client):
    headers = login(client, "cliente-a")
    response = client.post("/tickets", json=ticket_body(), headers=headers)

    assert response.status_code == 201
    assert response.json()["status"] == "abierto"


def test_r3_new_ticket_level_is_1(client):
    headers = login(client, "cliente-a")
    response = client.post("/tickets", json=ticket_body(), headers=headers)

    assert response.status_code == 201
    assert response.json()["level"] == 1


def test_r4_created_at_is_utc_iso8601(client):
    headers = login(client, "cliente-a")
    response = client.post("/tickets", json=ticket_body(), headers=headers)
    created_at = response.json()["created_at"]

    parsed = datetime.strptime(created_at, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    assert created_at.endswith("Z")
    assert abs(datetime.now(timezone.utc) - parsed) < timedelta(minutes=2)


def test_r5_missing_fields_are_rejected(client):
    headers = login(client, "cliente-a")
    response = client.post("/tickets", json={}, headers=headers)

    assert response.status_code == 400
    assert response.json()["missing"] == ["category", "priority", "description"]
    assert client.get("/tickets", headers=headers).json() == []

    blank = client.post(
        "/tickets",
        json=ticket_body(description=""),
        headers=headers,
    )
    assert blank.status_code == 400
    assert blank.json()["missing"] == ["description"]
    assert client.get("/tickets", headers=headers).json() == []


def test_r6_client_reads_own_ticket(client):
    headers = login(client, "cliente-a")
    created = client.post(
        "/tickets",
        json=ticket_body(category="En proceso", priority="Media", description="ruido en el auricular"),
        headers=headers,
    ).json()

    response = client.get(f"/tickets/{created['id']}", headers=headers)

    assert response.status_code == 200
    body = response.json()
    assert body["id"] == created["id"]
    assert body["responses"] == []
    assert {key: body[key] for key in TICKET_FIELDS} == created


def test_r7_unknown_ticket_is_not_found(client):
    headers = login(client, "cliente-a")
    missing = client.get(f"/tickets/{uuid.uuid4()}", headers=headers)
    malformed = client.get("/tickets/no-es-un-id", headers=headers)

    assert missing.status_code == 404
    assert missing.json() == {"detail": "el ticket no existe"}
    assert set(missing.json()) == {"detail"}
    assert malformed.status_code == 404
    assert malformed.json() == {"detail": "el ticket no existe"}


def test_r8_list_returns_only_own_tickets(client):
    owner = login(client, "cliente-a")
    other = login(client, "cliente-b")
    own = client.post("/tickets", json=ticket_body(category="Cerrado"), headers=owner)
    client.post("/tickets", json=ticket_body(description="otro cliente"), headers=other)

    response = client.get("/tickets", headers=owner)

    assert response.status_code == 200
    body = response.json()
    assert [item["id"] for item in body] == [own.json()["id"]]
    assert body[0]["client"] == "cliente-a"
    assert all(item["description"] != "otro cliente" for item in body)


def test_r9_list_is_empty_when_client_has_no_tickets(client):
    headers = login(client, "cliente-sin-tickets")
    response = client.get("/tickets", headers=headers)

    assert response.status_code == 200
    assert response.json() == []


def test_r10_invalid_priority_is_rejected(client):
    headers = login(client, "cliente-a")
    response = client.post("/tickets", json=ticket_body(priority="Urgente"), headers=headers)

    assert response.status_code == 400
    assert "missing" not in response.json()
    assert client.get("/tickets", headers=headers).json() == []


def test_r11_description_over_100_chars_is_rejected(client):
    headers = login(client, "cliente-a")
    accepted = client.post("/tickets", json=ticket_body(description="a" * 100), headers=headers)
    rejected = client.post("/tickets", json=ticket_body(description="a" * 101), headers=headers)

    assert accepted.status_code == 201
    assert rejected.status_code == 400
    listed = client.get("/tickets", headers=headers).json()
    assert [item["id"] for item in listed] == [accepted.json()["id"]]


def test_r12_other_clients_ticket_returns_404(client):
    owner = login(client, "cliente-a")
    other = login(client, "cliente-b")
    created = client.post(
        "/tickets",
        json=ticket_body(description="dato del otro cliente"),
        headers=owner,
    ).json()

    response = client.get(f"/tickets/{created['id']}", headers=other)

    assert response.status_code == 404
    assert response.json() == {"detail": "el ticket no existe"}
    assert "dato del otro cliente" not in response.text
    assert set(response.json()).isdisjoint(TICKET_FIELDS)


def test_r13_invalid_category_is_rejected(client):
    headers = login(client, "cliente-a")
    response = client.post("/tickets", json=ticket_body(category="Hardware"), headers=headers)

    assert response.status_code == 400
    assert client.get("/tickets", headers=headers).json() == []


def test_r14_requests_without_login_are_rejected(client):
    created = client.post("/tickets", json=ticket_body())
    listed = client.get("/tickets")
    missing = client.get(f"/tickets/{uuid.uuid4()}")
    bad = {"Authorization": "Bearer no-es-un-token"}
    bad_create = client.post("/tickets", json=ticket_body(description="con token malo"), headers=bad)
    bad_list = client.get("/tickets", headers=bad)
    bad_get = client.get(f"/tickets/{uuid.uuid4()}", headers=bad)

    assert created.status_code == 401
    assert listed.status_code == 401
    assert missing.status_code == 401
    assert bad_create.status_code == 401
    assert bad_list.status_code == 401
    assert bad_get.status_code == 401

    owner = login(client, "cliente-a")
    assert client.get("/tickets", headers=owner).json() == []
