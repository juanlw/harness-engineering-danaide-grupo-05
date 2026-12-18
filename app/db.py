import os

import psycopg
from psycopg.rows import dict_row

COLUMNS = (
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
            INSERT INTO tickets ({COLUMNS})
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
