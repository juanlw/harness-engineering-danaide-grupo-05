from datetime import datetime, timedelta, timezone

from app.db import connect
from tests.conftest import login, ticket_body

MARKS = ("first_response_breached", "resolution_breached")


def create_ticket(client, owner="cliente-a"):
    headers = login(client, owner, role="client")
    response = client.post("/tickets", json=ticket_body(), headers=headers)
    assert response.status_code == 201, response.text
    return response.json(), headers


def assign(client, ticket_id, assignee="agente-1"):
    agent = login(client, assignee, role="agent")
    response = client.post(
        f"/tickets/{ticket_id}/assign",
        json={"assignee": assignee},
        headers=agent,
    )
    assert response.status_code == 200, response.text
    return agent


def respond(client, ticket_id, agent):
    response = client.post(f"/tickets/{ticket_id}/responses", json={"text": "lo vemos"}, headers=agent)
    assert response.status_code == 201, response.text
    return response.json()


def set_due(ticket_id, first_response_offset=None, resolution_offset=None):
    """Mueve los vencimientos a ahora + offset (negativo = ya vencido)."""
    now = datetime.now(timezone.utc)
    with connect() as conn:
        if first_response_offset is not None:
            conn.execute(
                "UPDATE tickets SET first_response_due_at = %s WHERE id = %s",
                (now + first_response_offset, ticket_id),
            )
        if resolution_offset is not None:
            conn.execute(
                "UPDATE tickets SET resolution_due_at = %s WHERE id = %s",
                (now + resolution_offset, ticket_id),
            )


def set_level(ticket_id, level):
    with connect() as conn:
        conn.execute("UPDATE tickets SET level = %s WHERE id = %s", (level, ticket_id))


def set_response_time(response_id, moment):
    with connect() as conn:
        conn.execute("UPDATE responses SET created_at = %s WHERE id = %s", (moment, response_id))


def review(client, name="agente-revisor"):
    response = client.post("/sla/review", headers=login(client, name, role="agent"))
    assert response.status_code == 200, response.text
    return response.json()


def fetch(client, ticket_id):
    response = client.get(f"/tickets/{ticket_id}", headers=login(client, "agente-lector", role="agent"))
    assert response.status_code == 200, response.text
    return response.json()


PAST = timedelta(hours=-1)
FUTURE = timedelta(hours=1)


def test_r1_review_marks_first_response_breached_without_response(client):
    created, _ = create_ticket(client)
    set_due(created["id"], first_response_offset=PAST)

    review(client)

    body = fetch(client, created["id"])
    assert body["first_response_breached"] is True
    assert body["resolution_breached"] is False


def test_r1_late_response_still_marks_first_response_breached(client):
    created, _ = create_ticket(client)
    agent = assign(client, created["id"])
    response = respond(client, created["id"], agent)
    set_due(created["id"], first_response_offset=timedelta(hours=-2))
    set_response_time(response["id"], datetime.now(timezone.utc) - timedelta(hours=1))

    review(client)

    assert fetch(client, created["id"])["first_response_breached"] is True


def test_r2_response_on_time_does_not_mark_first_response(client):
    created, _ = create_ticket(client)
    agent = assign(client, created["id"])
    respond(client, created["id"], agent)
    set_due(created["id"], first_response_offset=timedelta(seconds=-1))
    with connect() as conn:
        conn.execute(
            "UPDATE responses SET created_at = (SELECT first_response_due_at FROM tickets WHERE id = %s)"
            " WHERE ticket_id = %s",
            (created["id"], created["id"]),
        )

    result = review(client)

    assert fetch(client, created["id"])["first_response_breached"] is False
    assert created["id"] not in result["marked"]


def test_r2_due_not_reached_is_not_marked(client):
    created, _ = create_ticket(client)
    set_due(created["id"], first_response_offset=FUTURE, resolution_offset=FUTURE)

    result = review(client)

    body = fetch(client, created["id"])
    assert body["first_response_breached"] is False
    assert body["resolution_breached"] is False
    assert result["marked"] == []


def test_r3_review_marks_resolution_breached(client):
    created, _ = create_ticket(client)
    agent = assign(client, created["id"])
    respond(client, created["id"], agent)
    set_due(created["id"], resolution_offset=PAST)

    review(client)

    body = fetch(client, created["id"])
    assert body["resolution_breached"] is True
    assert body["first_response_breached"] is False


def test_r4_assigned_ticket_escalates_one_level_per_new_mark(client):
    single, _ = create_ticket(client)
    agent = assign(client, single["id"])
    respond(client, single["id"], agent)
    set_due(single["id"], resolution_offset=PAST)

    double, _ = create_ticket(client)
    assign(client, double["id"])
    set_due(double["id"], first_response_offset=PAST, resolution_offset=PAST)

    review(client)

    assert fetch(client, single["id"])["level"] == 2
    assert fetch(client, double["id"])["level"] == 3


def test_r4_escalation_does_not_exceed_level_three(client):
    created, _ = create_ticket(client)
    assign(client, created["id"])
    set_level(created["id"], 2)
    set_due(created["id"], first_response_offset=PAST, resolution_offset=PAST)

    review(client)

    body = fetch(client, created["id"])
    assert body["level"] == 3
    assert body["first_response_breached"] is True
    assert body["resolution_breached"] is True


def test_r5_level_three_ticket_is_marked_without_level_change(client):
    created, _ = create_ticket(client)
    assign(client, created["id"])
    set_level(created["id"], 3)
    set_due(created["id"], first_response_offset=PAST)

    result = review(client)

    body = fetch(client, created["id"])
    assert body["first_response_breached"] is True
    assert body["level"] == 3
    assert created["id"] in result["marked"]


def test_r6_unassigned_ticket_is_marked_without_level_change(client):
    created, _ = create_ticket(client)
    set_due(created["id"], first_response_offset=PAST, resolution_offset=PAST)

    review(client)

    body = fetch(client, created["id"])
    assert body["first_response_breached"] is True
    assert body["resolution_breached"] is True
    assert body["level"] == 1
    assert body["assignee"] is None


def test_r6_later_assignment_does_not_escalate_old_mark(client):
    created, _ = create_ticket(client)
    set_due(created["id"], first_response_offset=PAST)
    review(client)
    assign(client, created["id"])

    review(client)

    assert fetch(client, created["id"])["level"] == 1


def test_r7_already_marked_deadline_does_not_escalate_again(client):
    created, _ = create_ticket(client)
    assign(client, created["id"])
    set_due(created["id"], first_response_offset=PAST)

    first = review(client)
    second = review(client)

    body = fetch(client, created["id"])
    assert body["level"] == 2
    assert created["id"] in first["marked"]
    assert created["id"] not in second["marked"]


def test_r7_second_deadline_escalates_once_more(client):
    created, _ = create_ticket(client)
    assign(client, created["id"])
    set_due(created["id"], first_response_offset=PAST)
    review(client)
    set_due(created["id"], resolution_offset=PAST)

    review(client)

    body = fetch(client, created["id"])
    assert body["level"] == 3
    assert body["resolution_breached"] is True


def test_r8_closed_tickets_are_not_marked_or_modified(client):
    created, owner = create_ticket(client)
    assign(client, created["id"])
    closed = client.post(f"/tickets/{created['id']}/close", headers=owner)
    assert closed.status_code == 200
    set_due(created["id"], first_response_offset=PAST, resolution_offset=PAST)
    before = fetch(client, created["id"])

    result = review(client)

    after = fetch(client, created["id"])
    assert after == before
    assert after["first_response_breached"] is False
    assert after["resolution_breached"] is False
    assert created["id"] not in result["marked"]


def test_r9_review_keeps_status_and_due_dates(client):
    unassigned, _ = create_ticket(client)
    set_due(unassigned["id"], first_response_offset=PAST, resolution_offset=PAST)
    assigned, _ = create_ticket(client)
    assign(client, assigned["id"])
    set_due(assigned["id"], first_response_offset=PAST, resolution_offset=PAST)
    before = {tid: fetch(client, tid) for tid in (unassigned["id"], assigned["id"])}

    review(client)

    for tid, old in before.items():
        new = fetch(client, tid)
        assert new["status"] == old["status"]
        assert new["first_response_due_at"] == old["first_response_due_at"]
        assert new["resolution_due_at"] == old["resolution_due_at"]
    assert fetch(client, assigned["id"])["level"] == 3


def test_r10_marks_travel_with_every_ticket_view(client):
    owner = login(client, "cliente-a", role="client")
    created = client.post("/tickets", json=ticket_body(), headers=owner)
    assert created.status_code == 201
    ticket_id = created.json()["id"]
    agent = login(client, "agente-1", role="agent")
    set_due(ticket_id, first_response_offset=PAST)
    review(client)

    fetched = client.get(f"/tickets/{ticket_id}", headers=owner)
    listed = client.get("/tickets", headers=owner)
    assigned = client.post(f"/tickets/{ticket_id}/assign", json={"assignee": "agente-1"}, headers=agent)
    escalated = client.post(f"/tickets/{ticket_id}/escalate", headers=agent)
    read_by_assignee = client.get(f"/tickets/{ticket_id}", headers=agent)
    closed = client.post(f"/tickets/{ticket_id}/close", headers=owner)

    for field in MARKS:
        assert created.json()[field] is False
    for response in (fetched, listed, assigned, escalated, read_by_assignee, closed):
        assert response.status_code == 200, response.text
    views = [
        fetched.json(),
        listed.json()[0],
        assigned.json(),
        escalated.json(),
        read_by_assignee.json(),
        closed.json(),
    ]
    for view in views:
        assert view["first_response_breached"] is True
        assert view["resolution_breached"] is False


def test_r11_review_returns_ids_of_marked_tickets(client):
    breached, _ = create_ticket(client)
    set_due(breached["id"], resolution_offset=PAST)
    on_time, _ = create_ticket(client)
    set_due(on_time["id"], first_response_offset=FUTURE, resolution_offset=FUTURE)

    first = review(client)
    second = review(client)

    assert first["marked"] == [breached["id"]]
    assert second["marked"] == []


def test_r12_client_cannot_request_review(client):
    created, owner = create_ticket(client)
    set_due(created["id"], first_response_offset=PAST, resolution_offset=PAST)

    response = client.post("/sla/review", headers=owner)

    assert response.status_code == 400
    body = fetch(client, created["id"])
    assert body["first_response_breached"] is False
    assert body["resolution_breached"] is False
    assert body["level"] == 1


def test_r12_review_without_authentication_is_rejected(client):
    created, _ = create_ticket(client)
    set_due(created["id"], first_response_offset=PAST, resolution_offset=PAST)

    missing = client.post("/sla/review")
    invalid = client.post("/sla/review", headers={"Authorization": "Bearer no-valido"})

    assert missing.status_code == 401
    assert invalid.status_code == 401
    body = fetch(client, created["id"])
    assert body["first_response_breached"] is False
    assert body["level"] == 1


def test_r1_review_skips_tickets_without_due_dates(client):
    created, _ = create_ticket(client)
    with connect() as conn:
        conn.execute(
            "UPDATE tickets SET first_response_due_at = NULL, resolution_due_at = NULL WHERE id = %s",
            (created["id"],),
        )

    result = review(client)

    assert result["marked"] == []
