import os

import psycopg
from psycopg.rows import dict_row

COLUMNS = (
    "id, client, category, priority, description, status, level, created_at, assignee, "
    "first_response_due_at, resolution_due_at, first_response_breached, resolution_breached"
)
INSERT_COLUMNS = (
    "id, client, category, priority, description, status, level, created_at, assignee, "
    "first_response_due_at, resolution_due_at"
)
RESPONSE_COLUMNS = "id, ticket_id, author, text, created_at"


def connect():
    return psycopg.connect(os.environ["DATABASE_URL"], row_factory=dict_row)


def init_db() -> None:
    with connect() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS tickets (
                id uuid PRIMARY KEY,
                client text NOT NULL,
                category text NOT NULL,
                priority text NOT NULL,
                description text NOT NULL,
                status text NOT NULL,
                level integer NOT NULL,
                created_at timestamptz NOT NULL,
                assignee text
            )
            """
        )
        conn.execute(
            """
            ALTER TABLE tickets
            ADD COLUMN IF NOT EXISTS assignee text
            """
        )
        conn.execute(
            """
            ALTER TABLE tickets
            ADD COLUMN IF NOT EXISTS first_response_due_at timestamptz
            """
        )
        conn.execute(
            """
            ALTER TABLE tickets
            ADD COLUMN IF NOT EXISTS resolution_due_at timestamptz
            """
        )
        conn.execute(
            """
            ALTER TABLE tickets
            ADD COLUMN IF NOT EXISTS first_response_breached boolean NOT NULL DEFAULT false
            """
        )
        conn.execute(
            """
            ALTER TABLE tickets
            ADD COLUMN IF NOT EXISTS resolution_breached boolean NOT NULL DEFAULT false
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS responses (
                id uuid PRIMARY KEY,
                ticket_id uuid NOT NULL REFERENCES tickets(id),
                author text NOT NULL,
                text text NOT NULL,
                created_at timestamptz NOT NULL
            )
            """
        )


def backfill_missing_due_dates(sla_hours: dict) -> None:
    """Completa vencimientos nulos desde created_at. No pisa fechas ya guardadas."""
    with connect() as conn:
        for priority, (first_hours, resolution_hours) in sla_hours.items():
            conn.execute(
                """
                UPDATE tickets
                SET first_response_due_at = COALESCE(
                        first_response_due_at,
                        created_at + make_interval(hours => %s)
                    ),
                    resolution_due_at = COALESCE(
                        resolution_due_at,
                        created_at + make_interval(hours => %s)
                    )
                WHERE priority = %s
                  AND (first_response_due_at IS NULL OR resolution_due_at IS NULL)
                """,
                (first_hours, resolution_hours, priority),
            )


def truncate_tickets() -> None:
    with connect() as conn:
        conn.execute("TRUNCATE responses, tickets")


def insert_ticket(
    ticket_id,
    client,
    category,
    priority,
    description,
    status,
    level,
    created_at,
    first_response_due_at,
    resolution_due_at,
    assignee=None,
):
    with connect() as conn:
        return conn.execute(
            f"""
            INSERT INTO tickets ({INSERT_COLUMNS})
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            RETURNING {COLUMNS}
            """,
            (
                ticket_id,
                client,
                category,
                priority,
                description,
                status,
                level,
                created_at,
                assignee,
                first_response_due_at,
                resolution_due_at,
            ),
        ).fetchone()


def get_ticket(ticket_id):
    with connect() as conn:
        return conn.execute(
            f"SELECT {COLUMNS} FROM tickets WHERE id = %s",
            (ticket_id,),
        ).fetchone()


def list_tickets(client):
    with connect() as conn:
        return conn.execute(
            f"SELECT {COLUMNS} FROM tickets WHERE client = %s ORDER BY created_at, id",
            (client,),
        ).fetchall()


def assign_ticket(ticket_id, assignee, status):
    with connect() as conn:
        return conn.execute(
            f"""
            UPDATE tickets
            SET assignee = %s, status = %s
            WHERE id = %s
            RETURNING {COLUMNS}
            """,
            (assignee, status, ticket_id),
        ).fetchone()


def set_ticket_level(ticket_id, level):
    with connect() as conn:
        return conn.execute(
            f"""
            UPDATE tickets
            SET level = %s
            WHERE id = %s
            RETURNING {COLUMNS}
            """,
            (level, ticket_id),
        ).fetchone()


def close_ticket(ticket_id, status):
    with connect() as conn:
        return conn.execute(
            f"""
            UPDATE tickets
            SET status = %s
            WHERE id = %s
            RETURNING {COLUMNS}
            """,
            (status, ticket_id),
        ).fetchone()


def insert_response(response_id, ticket_id, author, text, created_at):
    with connect() as conn:
        return conn.execute(
            f"""
            INSERT INTO responses ({RESPONSE_COLUMNS})
            VALUES (%s, %s, %s, %s, %s)
            RETURNING {RESPONSE_COLUMNS}
            """,
            (response_id, ticket_id, author, text, created_at),
        ).fetchone()


def list_responses(ticket_id):
    with connect() as conn:
        return conn.execute(
            f"""
            SELECT {RESPONSE_COLUMNS}
            FROM responses
            WHERE ticket_id = %s
            ORDER BY created_at ASC, id ASC
            """,
            (ticket_id,),
        ).fetchall()


def review_sla(now, closed_status, max_level):
    """Marca plazos de SLA vencidos y escala. Devuelve los ids de los tickets marcados."""
    marked = []
    with connect() as conn:
        rows = conn.execute(
            """
            SELECT t.id, t.level, t.assignee,
                   COALESCE(
                       NOT t.first_response_breached
                       AND t.first_response_due_at < %(now)s
                       AND NOT EXISTS (
                           SELECT 1 FROM responses r
                           WHERE r.ticket_id = t.id
                             AND r.created_at <= t.first_response_due_at
                       ),
                       false
                   ) AS first_response_new,
                   COALESCE(
                       NOT t.resolution_breached
                       AND t.resolution_due_at < %(now)s,
                       false
                   ) AS resolution_new
            FROM tickets t
            WHERE t.status <> %(closed)s
            ORDER BY t.created_at, t.id
            FOR UPDATE OF t
            """,
            {"now": now, "closed": closed_status},
        ).fetchall()
        for row in rows:
            new_marks = int(row["first_response_new"]) + int(row["resolution_new"])
            if new_marks == 0:
                continue
            level = row["level"]
            if row["assignee"] is not None:
                level = min(level + new_marks, max_level)
            conn.execute(
                """
                UPDATE tickets
                SET first_response_breached = first_response_breached OR %s,
                    resolution_breached = resolution_breached OR %s,
                    level = %s
                WHERE id = %s
                """,
                (row["first_response_new"], row["resolution_new"], level, row["id"]),
            )
            marked.append(row["id"])
    return marked


def count_open_by_level(closed_status):
    with connect() as conn:
        rows = conn.execute(
            "SELECT level, count(*) AS total FROM tickets WHERE status <> %s GROUP BY level",
            (closed_status,),
        ).fetchall()
    return {row["level"]: row["total"] for row in rows}


def count_closed_breaches(closed_status):
    """Por prioridad: cerrados y vencidos de cada plazo, solo sobre tickets cerrados."""
    with connect() as conn:
        return conn.execute(
            """
            SELECT priority,
                   count(*) AS closed,
                   count(*) FILTER (WHERE first_response_breached) AS first_response_breached,
                   count(*) FILTER (WHERE resolution_breached) AS resolution_breached
            FROM tickets
            WHERE status = %s
            GROUP BY priority
            """,
            (closed_status,),
        ).fetchall()
