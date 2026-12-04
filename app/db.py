import os

import psycopg
from psycopg.rows import dict_row

COLUMNS = "id, client, category, priority, description, status, level, created_at"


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
                created_at timestamptz NOT NULL
            )
            """
        )


def truncate_tickets() -> None:
    with connect() as conn:
        conn.execute("TRUNCATE tickets")


def insert_ticket(ticket_id, client, category, priority, description, status, level, created_at):
    with connect() as conn:
        return conn.execute(
            f"""
            INSERT INTO tickets ({COLUMNS})
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            RETURNING {COLUMNS}
            """,
            (ticket_id, client, category, priority, description, status, level, created_at),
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
