from datetime import datetime, timedelta, timezone

from app.auth import user_from_token
from app.db import connect
from tests.conftest import login, ticket_body

OPEN_REPORT = "/reports/open-by-level"
SLA_REPORT = "/reports/sla-compliance"
PRIORITIES = ("Crítica", "Alta", "Media", "Baja")
EMPTY = {"closed": 0, "breached": 0, "met": 0, "compliance_pct": None}


def operations(client):
    return login(client, "ops-1", role="operations")


def create(client, priority="Alta", owner="cliente-a"):
    headers = login(client, owner, role="client")
    response = client.post("/tickets", json=ticket_body(priority=priority), headers=headers)
    assert response.status_code == 201, response.text
    return response.json()["id"], headers


def assign(client, ticket_id, assignee="agente-1"):
    agent = login(client, assignee, role="agent")
    response = client.post(f"/tickets/{ticket_id}/assign", json={"assignee": assignee}, headers=agent)
    assert response.status_code == 200, response.text
    return agent


def close(client, ticket_id, owner):
    response = client.post(f"/tickets/{ticket_id}/close", headers=owner)
    assert response.status_code == 200, response.text


def set_fields(ticket_id, **fields):
    assignments = ", ".join(f"{name} = %s" for name in fields)
    with connect() as conn:
        conn.execute(f"UPDATE tickets SET {assignments} WHERE id = %s", (*fields.values(), ticket_id))


def closed_ticket(client, priority="Alta", first_response=False, resolution=False):
    ticket_id, owner = create(client, priority=priority)
    assign(client, ticket_id)
    set_fields(ticket_id, first_response_breached=first_response, resolution_breached=resolution)
    close(client, ticket_id, owner)
    return ticket_id


def open_report(client):
    response = client.get(OPEN_REPORT, headers=operations(client))
    assert response.status_code == 200, response.text
    return {item["level"]: item["open"] for item in response.json()["levels"]}


def sla_report(client):
    response = client.get(SLA_REPORT, headers=operations(client))
    assert response.status_code == 200, response.text
    return response.json()


def snapshot():
    with connect() as conn:
        return conn.execute("SELECT * FROM tickets ORDER BY id").fetchall()


def test_r1_login_with_operations_role_issues_operations_credential(client):
    response = client.post("/login", json={"client": "ops-1", "role": "operations"})

    assert response.status_code == 200, response.text
    assert response.json()["role"] == "operations"
    assert user_from_token(response.json()["token"]) == {"name": "ops-1", "role": "operations"}


def test_r2_open_report_counts_open_and_in_progress_by_level(client):
    create(client)
    in_progress, _ = create(client)
    assign(client, in_progress)
    level_three, _ = create(client)
    agent = assign(client, level_three)
    for _ in range(2):
        escalated = client.post(f"/tickets/{level_three}/escalate", headers=agent)
        assert escalated.status_code == 200, escalated.text

    report = open_report(client)

    assert report == {1: 2, 2: 0, 3: 1}


def test_r2_open_report_lists_all_levels_when_empty(client):
    response = client.get(OPEN_REPORT, headers=operations(client))

    assert response.status_code == 200
    assert response.json()["levels"] == [
        {"level": 1, "open": 0},
        {"level": 2, "open": 0},
        {"level": 3, "open": 0},
    ]


def test_r3_open_report_ignores_closed_tickets(client):
    closed_ticket(client)
    still_open, _ = create(client)
    set_fields(still_open, level=2)

    report = open_report(client)

    assert report == {1: 0, 2: 1, 3: 0}


def test_r4_compliance_counts_closed_breached_and_met_per_deadline(client):
    closed_ticket(client, first_response=True, resolution=True)
    closed_ticket(client, first_response=True)
    closed_ticket(client)

    total = sla_report(client)["total"]

    assert total["first_response"]["closed"] == 3
    assert total["first_response"]["breached"] == 2
    assert total["first_response"]["met"] == 1
    assert total["resolution"]["closed"] == 3
    assert total["resolution"]["breached"] == 1
    assert total["resolution"]["met"] == 2


def test_r4_compliance_uses_marks_set_by_sla_review(client):
    ticket_id, owner = create(client)
    assign(client, ticket_id)
    set_fields(ticket_id, first_response_due_at=datetime.now(timezone.utc) - timedelta(hours=1))
    review = client.post("/sla/review", headers=login(client, "agente-revisor", role="agent"))
    assert review.status_code == 200
    close(client, ticket_id, owner)

    total = sla_report(client)["total"]

    assert total["first_response"]["breached"] == 1
    assert total["resolution"]["met"] == 1


def test_r5_compliance_percentage_rounded_to_one_decimal(client):
    closed_ticket(client, first_response=True)
    closed_ticket(client)
    closed_ticket(client)

    total = sla_report(client)["total"]

    assert total["first_response"]["compliance_pct"] == 66.7
    assert total["resolution"]["compliance_pct"] == 100.0


def test_r5_compliance_percentage_rounds_half_up(client):
    from app.main import compliance

    assert compliance(400, 351)["compliance_pct"] == 12.3
    assert compliance(8, 7)["compliance_pct"] == 12.5
    assert compliance(3, 1)["compliance_pct"] == 66.7


def test_r6_without_closed_tickets_counts_are_zero_and_percentage_empty(client):
    create(client)

    report = sla_report(client)

    assert report["total"] == {"first_response": EMPTY, "resolution": EMPTY}
    for priority in PRIORITIES:
        assert report["by_priority"][priority] == {"first_response": EMPTY, "resolution": EMPTY}


def test_r7_compliance_includes_total_and_every_priority(client):
    closed_ticket(client, priority="Crítica", resolution=True)
    closed_ticket(client, priority="Crítica")
    closed_ticket(client, priority="Baja", first_response=True)

    report = sla_report(client)

    assert list(report["by_priority"]) == list(PRIORITIES)
    critica = report["by_priority"]["Crítica"]
    assert critica["resolution"] == {"closed": 2, "breached": 1, "met": 1, "compliance_pct": 50.0}
    assert critica["first_response"]["compliance_pct"] == 100.0
    baja = report["by_priority"]["Baja"]
    assert baja["first_response"] == {"closed": 1, "breached": 1, "met": 0, "compliance_pct": 0.0}
    assert report["by_priority"]["Alta"] == {"first_response": EMPTY, "resolution": EMPTY}
    assert report["by_priority"]["Media"] == {"first_response": EMPTY, "resolution": EMPTY}
    assert report["total"]["first_response"]["closed"] == 3
    assert report["total"]["first_response"]["breached"] == 1
    assert report["total"]["resolution"]["breached"] == 1


def test_r8_compliance_ignores_tickets_not_closed(client):
    closed_ticket(client)
    breached_open, _ = create(client)
    set_fields(breached_open, first_response_breached=True, resolution_breached=True)
    breached_in_progress, _ = create(client)
    assign(client, breached_in_progress)
    set_fields(breached_in_progress, first_response_breached=True)

    total = sla_report(client)["total"]

    assert total["first_response"] == {"closed": 1, "breached": 0, "met": 1, "compliance_pct": 100.0}
    assert total["resolution"] == {"closed": 1, "breached": 0, "met": 1, "compliance_pct": 100.0}


def test_r9_reports_do_not_modify_tickets(client):
    closed_ticket(client, first_response=True)
    pending, _ = create(client)
    set_fields(pending, level=2, resolution_breached=True)
    before = snapshot()

    open_report(client)
    sla_report(client)

    assert snapshot() == before


def test_r10_client_and_agent_cannot_see_reports(client):
    create(client)
    client_headers = login(client, "cliente-a", role="client")
    agent_headers = login(client, "agente-1", role="agent")
    before = snapshot()

    for path in (OPEN_REPORT, SLA_REPORT):
        for headers in (client_headers, agent_headers):
            response = client.get(path, headers=headers)
            assert response.status_code == 400, (path, response.text)
            assert "levels" not in response.json()
            assert "total" not in response.json()
    assert snapshot() == before


def test_r11_reports_without_valid_authentication_are_rejected(client):
    for path in (OPEN_REPORT, SLA_REPORT):
        missing = client.get(path)
        invalid = client.get(path, headers={"Authorization": "Bearer no-valido"})
        assert missing.status_code == 401
        assert invalid.status_code == 401
