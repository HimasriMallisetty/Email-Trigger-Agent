"""
Persists a record of every email the agent processed — what it was,
how it was categorized, and what action was taken (draft only, or
actually sent). This is what lets you review the agent's decisions
after the fact instead of just trusting it silently.
"""
import sqlite3
import json
from datetime import datetime, timezone

import config


def _get_connection():
    conn = sqlite3.connect(config.DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = _get_connection()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS processed_emails (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT NOT NULL,
            sender TEXT NOT NULL,
            subject TEXT NOT NULL,
            category TEXT NOT NULL,
            urgency TEXT NOT NULL,
            summary TEXT NOT NULL,
            suggested_reply TEXT NOT NULL,
            action_taken TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()


def log_processed_email(email_dict, triage_result, action_taken):
    conn = _get_connection()
    conn.execute(
        "INSERT INTO processed_emails "
        "(timestamp, sender, subject, category, urgency, summary, suggested_reply, action_taken) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (
            datetime.now(timezone.utc).isoformat(),
            email_dict["sender"],
            email_dict["subject"],
            triage_result["category"],
            triage_result["urgency"],
            triage_result["summary"],
            triage_result["suggested_reply"],
            action_taken,
        ),
    )
    conn.commit()
    conn.close()


def get_recent(limit=20):
    conn = _get_connection()
    rows = conn.execute(
        "SELECT * FROM processed_emails ORDER BY id DESC LIMIT ?", (limit,)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]
