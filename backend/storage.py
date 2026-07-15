"""SQLite ticket storage.

One flat tickets table. Tickets get a human-friendly TCK-XXXXX id where
XXXXX is a zero-padded sequence based on the row count.
"""

import json
import os
import sqlite3

DB_PATH = os.path.join(os.path.dirname(__file__), "tickets.db")


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    """Create the tickets table if it doesn't exist yet."""
    with _connect() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS tickets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ticket_id TEXT UNIQUE,
                customer_name TEXT,
                customer_email TEXT,
                title TEXT,
                description TEXT,
                reference_id TEXT,
                department TEXT,
                complaint_type TEXT,
                priority TEXT,
                confidence REAL,
                reason TEXT,
                required_information TEXT,
                needs_human_review INTEGER,
                department_email_sent INTEGER,
                customer_response TEXT
            )
            """
        )
        conn.commit()


def next_ticket_id() -> str:
    """Generate the next TCK-XXXXX id from the current row count."""
    with _connect() as conn:
        row = conn.execute("SELECT COUNT(*) AS n FROM tickets").fetchone()
        seq = (row["n"] if row else 0) + 1
    return f"TCK-{seq:05d}"


def save_ticket(ticket: dict) -> None:
    """Insert a ticket. `required_information` is stored as JSON text."""
    with _connect() as conn:
        conn.execute(
            """
            INSERT INTO tickets (
                ticket_id, customer_name, customer_email, title, description,
                reference_id, department, complaint_type, priority, confidence,
                reason, required_information, needs_human_review,
                department_email_sent, customer_response
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                ticket.get("ticket_id"),
                ticket.get("customer_name"),
                ticket.get("customer_email"),
                ticket.get("title"),
                ticket.get("description"),
                ticket.get("reference_id"),
                ticket.get("department"),
                ticket.get("complaint_type"),
                ticket.get("priority"),
                ticket.get("confidence"),
                ticket.get("reason"),
                json.dumps(ticket.get("required_information", [])),
                1 if ticket.get("needs_human_review") else 0,
                1 if ticket.get("department_email_sent") else 0,
                ticket.get("customer_response"),
            ),
        )
        conn.commit()


def get_ticket(ticket_id: str) -> dict | None:
    """Read a ticket back by its TCK id (handy for debugging)."""
    with _connect() as conn:
        row = conn.execute(
            "SELECT * FROM tickets WHERE ticket_id = ?", (ticket_id,)
        ).fetchone()
    if not row:
        return None
    data = dict(row)
    data["required_information"] = json.loads(data.get("required_information") or "[]")
    data["needs_human_review"] = bool(data["needs_human_review"])
    data["department_email_sent"] = bool(data["department_email_sent"])
    return data
