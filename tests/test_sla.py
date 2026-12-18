from datetime import datetime, timedelta, timezone

from app.db import backfill_missing_due_dates, connect
from app.main import SLA_HOURS
from tests.conftest import login, ticket_body

DUE_FIELDS = ("first_response_due_at", "resolution_due_at")
SLA = {
    "Crítica": (1, 4),
    "Alta": (4, 8),
    "Media": (8, 24),
    "Baja": (24, 72),
}


def due_after(created_at: str, hours: int) -> str:
    base = datetime.strptime(created_at, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    return (base + timedelta(hours=hours)).strftime("%Y-%m-%dT%H:%M:%SZ")


def create_ticket(client, owner="cliente-a", priority="Alta"):
    headers = login(client, owner, role="client")
    response = client.post("/tickets", json=ticket_body(priority=priority), headers=headers)
    assert response.status_code == 201, response.text
    return response.json(), headers


def assert_sla(body, priority):
    first_hours, resolution_hours = SLA[priority]
    assert body["first_response_due_at"] == due_after(body["created_at"], first_hours)
    assert body["resolution_due_at"] == due_after(body["created_at"], resolution_hours)
    assert body["first_response_due_at"].endswith("Z")
    assert body["resolution_due_at"].endswith("Z")


def test_r1_critica_sets_first_response_and_resolution_due(client):
    created, _ = create_ticket(client, priority="Crítica")
    assert_sla(created, "Crítica")


def test_r2_alta_sets_first_response_and_resolution_due(client):
    created, _ = create_ticket(client, priority="Alta")
    assert_sla(created, "Alta")


def test_r3_media_sets_first_response_and_resolution_due(client):
    created, _ = create_ticket(client, priority="Media")
    assert_sla(created, "Media")


def test_r4_baja_sets_first_response_and_resolution_due(client):
    created, _ = create_ticket(client, priority="Baja")
    assert_sla(created, "Baja")


def test_r5_due_dates_travel_with_every_ticket_view(client):
    created, owner = create_ticket(client)
    expected = {field: created[field] for field in DUE_FIELDS}
    agent = login(client, "agente-1", role="agent")

    listed = client.get("/tickets", headers=owner)
    assigned = client.post(
        f"/tickets/{created['id']}/assign",
        json={"assignee": "agente-1"},
        headers=agent,
    )
    escalated = client.post(f"/tickets/{created['id']}/escalate", headers=agent)
    closed = client.post(f"/tickets/{created['id']}/close", headers=owner)
    fetched = client.get(f"/tickets/{created['id']}", headers=owner)

    assert listed.status_code == 200
    assert listed.json()[0]["id"] == created["id"]
    assert {field: listed.json()[0][field] for field in DUE_FIELDS} == expected
    assert assigned.status_code == 200
    assert {field: assigned.json()[field] for field in DUE_FIELDS} == expected
    assert escalated.status_code == 200
    assert {field: escalated.json()[field] for field in DUE_FIELDS} == expected
    assert closed.status_code == 200
    assert {field: closed.json()[field] for field in DUE_FIELDS} == expected
    assert fetched.status_code == 200
    assert {field: fetched.json()[field] for field in DUE_FIELDS} == expected


def test_r6_operations_do_not_change_due_dates(client):
    created, owner = create_ticket(client)
    expected = {field: created[field] for field in DUE_FIELDS}
    agent = login(client, "agente-1", role="agent")

    assigned = client.post(
        f"/tickets/{created['id']}/assign",
        json={"assignee": "agente-1"},
        headers=agent,
    )
    after_assign = client.get(f"/tickets/{created['id']}", headers=owner).json()
    answered = client.post(
        f"/tickets/{created['id']}/responses",
        json={"text": "ya lo vemos"},
        headers=agent,
    )
    after_response = client.get(f"/tickets/{created['id']}", headers=owner).json()
    escalated = client.post(f"/tickets/{created['id']}/escalate", headers=agent)
    after_escalate = client.get(f"/tickets/{created['id']}", headers=owner).json()
    closed = client.post(f"/tickets/{created['id']}/close", headers=owner)
    after_close = client.get(f"/tickets/{created['id']}", headers=owner).json()

    assert assigned.status_code == 200
    assert answered.status_code == 201
    assert escalated.status_code == 200
    assert closed.status_code == 200

    assert {field: after_assign[field] for field in DUE_FIELDS} == expected
    assert {field: after_response[field] for field in DUE_FIELDS} == expected
    assert {field: after_escalate[field] for field in DUE_FIELDS} == expected
    assert {field: after_close[field] for field in DUE_FIELDS} == expected


def test_backfill_fills_due_dates_missing_on_older_tickets(client):
    created, owner = create_ticket(client, priority="Alta")
    with connect() as conn:
        conn.execute(
            """
            UPDATE tickets
            SET first_response_due_at = NULL, resolution_due_at = NULL
            WHERE id = %s
            """,
            (created["id"],),
        )

    backfill_missing_due_dates(SLA_HOURS)

    refreshed = client.get(f"/tickets/{created['id']}", headers=owner).json()
    assert_sla(refreshed, "Alta")
    again = dict(refreshed)
    backfill_missing_due_dates(SLA_HOURS)
    second = client.get(f"/tickets/{created['id']}", headers=owner).json()
    assert {field: second[field] for field in DUE_FIELDS} == {field: again[field] for field in DUE_FIELDS}
