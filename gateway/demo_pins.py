"""Shared routing overrides for the host Agent, Gateway and demo console."""

import sqlite3
import time
from contextlib import closing
from datetime import datetime, timezone
from ipaddress import ip_address
from pathlib import Path

DATABASE = Path(__file__).resolve().parents[1] / "var" / "dacn-demo-pins.sqlite3"
SCHEMA = """
CREATE TABLE IF NOT EXISTS demo_pins (
    src_ip TEXT PRIMARY KEY,
    session_id TEXT,
    risk_score INTEGER,
    pinned_at REAL,
    reset_at REAL NOT NULL DEFAULT 0
)
"""


def _writer():
    DATABASE.parent.mkdir(parents=True, exist_ok=True)
    return sqlite3.connect(DATABASE, timeout=2)


def _read(query, parameters=()):
    if not DATABASE.exists():
        return []
    with closing(sqlite3.connect(DATABASE.as_uri() + "?mode=ro", uri=True, timeout=0.5)) as db:
        db.row_factory = sqlite3.Row
        return db.execute(query, parameters).fetchall()


def _session_timestamp(value):
    if not isinstance(value, str):
        return None
    try:
        timestamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if timestamp.tzinfo is None:
        timestamp = timestamp.replace(tzinfo=timezone.utc)
    return timestamp.timestamp()


def pin_ip(src_ip, session_id, risk_score, session_started):
    """Keep the first reason; reject any session opened before the last reset."""
    started = _session_timestamp(session_started)
    if not session_id or started is None:
        return False
    with closing(_writer()) as db, db:
        db.execute(SCHEMA)
        result = db.execute(
            """
            INSERT INTO demo_pins (src_ip, session_id, risk_score, pinned_at)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(src_ip) DO UPDATE SET
                session_id = excluded.session_id,
                risk_score = excluded.risk_score,
                pinned_at = excluded.pinned_at
            WHERE demo_pins.session_id IS NULL AND ? > demo_pins.reset_at
            """,
            (str(ip_address(src_ip)), session_id, risk_score, time.time(), started),
        )
        return result.rowcount == 1


def is_pinned(src_ip):
    return bool(_read(
        "SELECT 1 FROM demo_pins WHERE src_ip = ? AND session_id IS NOT NULL",
        (str(ip_address(src_ip)),),
    ))


def read_pin_state(src_ip):
    rows = _read(
        "SELECT session_id, pinned_at, reset_at FROM demo_pins WHERE src_ip = ?",
        (str(ip_address(src_ip)),),
    )
    return dict(rows[0]) if rows else {}


def pinned_ips():
    return _read(
        "SELECT src_ip, session_id, risk_score, pinned_at FROM demo_pins "
        "WHERE session_id IS NOT NULL ORDER BY pinned_at DESC"
    )


def reset_ip(src_ip):
    with closing(_writer()) as db, db:
        db.execute(SCHEMA)
        db.execute(
            """
            INSERT INTO demo_pins (src_ip, reset_at) VALUES (?, ?)
            ON CONFLICT(src_ip) DO UPDATE SET
                session_id = NULL, risk_score = NULL, pinned_at = NULL,
                reset_at = excluded.reset_at
            """,
            (str(ip_address(src_ip)), time.time()),
        )
