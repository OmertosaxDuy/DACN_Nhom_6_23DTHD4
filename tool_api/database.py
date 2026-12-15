import sqlite3
from contextlib import closing
from datetime import datetime, timezone

DB_PATH = "/database/cyber_deception.db"


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def get_session_authentication_window(session_id, window_seconds=300, threshold=5):
    """Count failed logins across sessions of this IP before the selected session's last event."""
    with closing(get_connection()) as conn:
        row = conn.execute("""
            WITH target AS (
                SELECT s.src_ip, COALESCE(
                    (SELECT MAX(julianday(e.timestamp))
                     FROM events e WHERE e.session_id = s.session_id),
                    julianday(s.start_time)
                ) AS anchor
                FROM sessions s WHERE s.session_id = ?
            )
            SELECT target.src_ip, target.anchor, COUNT(l.id) AS failures
            FROM target
            LEFT JOIN login_attempts l
                ON l.src_ip = target.src_ip AND l.success = 0
                AND julianday(l.timestamp) >= target.anchor - ? / 86400.0
                AND julianday(l.timestamp) <= target.anchor
            GROUP BY target.src_ip, target.anchor
        """, (session_id, window_seconds)).fetchone()
    if row is None or row["anchor"] is None:
        return None
    return {
        "src_ip": row["src_ip"],
        "window_seconds": window_seconds,
        "failed_attempts": row["failures"],
        "threshold": threshold,
        "detected": row["failures"] >= threshold,
    }


def get_session(session_id):
    conn = get_connection()

    row = conn.execute(
        """
        SELECT *
        FROM sessions
        WHERE session_id = ?
        """,
        (session_id,)
    ).fetchone()

    conn.close()

    return dict(row) if row else None


def get_commands(session_id):
    conn = get_connection()

    rows = conn.execute(
        """
        SELECT timestamp, command
        FROM commands
        WHERE session_id = ?
        ORDER BY timestamp ASC
        """,
        (session_id,)
    ).fetchall()

    conn.close()

    return [dict(row) for row in rows]


def get_events(session_id):
    conn = get_connection()

    rows = conn.execute(
        """
        SELECT event_id, event_type, timestamp, src_ip, message
        FROM events
        WHERE session_id = ?
        ORDER BY timestamp ASC
        """,
        (session_id,)
    ).fetchall()

    conn.close()

    return [dict(row) for row in rows]


def get_login_attempts_by_ip(src_ip):
    conn = get_connection()

    rows = conn.execute(
        """
        SELECT
            session_id,
            timestamp,
            username,
            password,
            success
        FROM login_attempts
        WHERE src_ip = ?
        ORDER BY timestamp ASC
        """,
        (src_ip,)
    ).fetchall()

    conn.close()

    return [dict(row) for row in rows]


def get_sessions_by_ip(src_ip):
    conn = get_connection()

    rows = conn.execute(
        """
        SELECT *
        FROM sessions
        WHERE src_ip = ?
        ORDER BY start_time DESC
        """,
        (src_ip,)
    ).fetchall()

    conn.close()

    return [dict(row) for row in rows]

def get_statistics():
    conn = get_connection()

    total_sessions = conn.execute(
        "SELECT COUNT(*) FROM sessions"
    ).fetchone()[0]

    total_commands = conn.execute(
        "SELECT COUNT(*) FROM commands"
    ).fetchone()[0]

    total_logins = conn.execute(
        "SELECT COUNT(*) FROM login_attempts"
    ).fetchone()[0]

    failed_logins = conn.execute(
        """
        SELECT COUNT(*)
        FROM login_attempts
        WHERE success = 0
        """
    ).fetchone()[0]

    unique_ips = conn.execute(
        """
        SELECT COUNT(DISTINCT src_ip)
        FROM sessions
        """
    ).fetchone()[0]

    conn.close()

    return {
        "total_sessions": total_sessions,
        "total_commands": total_commands,
        "total_login_attempts": total_logins,
        "failed_logins": failed_logins,
        "unique_ips": unique_ips,
    }

def detect_bruteforce(src_ip, threshold=5):
    conn = get_connection()

    count = conn.execute(
        """
        SELECT COUNT(*)
        FROM login_attempts
        WHERE src_ip = ?
        AND success = 0
        """,
        (src_ip,)
    ).fetchone()[0]

    conn.close()

    return {
        "src_ip": src_ip,
        "failed_attempts": count,
        "threshold": threshold,
        "detected": count >= threshold
    }

def get_recent_activity(session_id, limit=10):
    conn = get_connection()

    rows = conn.execute(
        """
        SELECT event_id, event_type, timestamp, message
        FROM events
        WHERE session_id = ?
        ORDER BY timestamp DESC
        LIMIT ?
        """,
        (session_id, limit)
    ).fetchall()

    conn.close()

    return [dict(row) for row in rows]

def detect_bruteforce(src_ip, threshold=5):
    conn = get_connection()

    count = conn.execute(
        """
        SELECT COUNT(*)
        FROM login_attempts
        WHERE src_ip = ?
          AND success = 0
        """,
        (src_ip,)
    ).fetchone()[0]

    conn.close()

    return {
        "src_ip": src_ip,
        "failed_attempts": count,
        "threshold": threshold,
        "detected": count >= threshold
    }

def get_recent_activity(session_id, limit=10):
    conn = get_connection()

    rows = conn.execute(
        """
        SELECT
            event_id,
            event_type,
            timestamp,
            src_ip,
            message
        FROM events
        WHERE session_id = ?
        ORDER BY timestamp DESC
        LIMIT ?
        """,
        (session_id, limit)
    ).fetchall()

    conn.close()

    return [dict(row) for row in rows]

def save_deception_event(session_id, timestamp, action, result, *, artifact_snapshot=None):
    with closing(get_connection()) as conn, conn:
        cursor = conn.execute(
            """
            INSERT INTO deception_events (session_id, timestamp, action, result)
            VALUES (?, ?, ?, ?)
            """,
            (session_id, timestamp, action, result),
        )
        event_id = cursor.lastrowid
        if artifact_snapshot is not None:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS artifact_snapshots (
                    event_id INTEGER PRIMARY KEY REFERENCES deception_events(id),
                    filename TEXT NOT NULL,
                    content_before TEXT,
                    content_after TEXT NOT NULL
                )
            """)
            conn.execute("""
                INSERT INTO artifact_snapshots
                    (event_id, filename, content_before, content_after)
                VALUES (?, ?, ?, ?)
            """, (event_id, *artifact_snapshot))
        return event_id


def get_artifact_snapshot(session_id, event_id):
    with closing(get_connection()) as conn:
        table = conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'artifact_snapshots'"
        ).fetchone()
        if table is None:
            return None
        row = conn.execute("""
            SELECT s.filename, s.content_before, s.content_after
            FROM artifact_snapshots AS s
            JOIN deception_events AS e ON e.id = s.event_id
            WHERE e.session_id = ? AND e.id = ? AND e.action = 'update_artifact'
        """, (session_id, event_id)).fetchone()
        return dict(row) if row else None


def get_deception_history(session_id):
    with closing(get_connection()) as conn:
        has_snapshots = conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'artifact_snapshots'"
        ).fetchone()
        fields = "e.id, e.session_id, e.timestamp, e.action, e.result"
        source = "deception_events AS e"
        if has_snapshots:
            fields += (
                ", CASE WHEN s.event_id IS NOT NULL AND s.content_before IS NOT NULL "
                "THEN s.content_before <> s.content_after END AS content_changed"
            )
            source += " LEFT JOIN artifact_snapshots AS s ON s.event_id = e.id AND e.action = 'update_artifact'"
        else:
            fields += ", NULL AS content_changed"
        rows = conn.execute(
            f"SELECT {fields} FROM {source} WHERE e.session_id = ? ORDER BY e.timestamp, e.id",
            (session_id,),
        ).fetchall()
        return [
            {**row, "content_changed": None if row["content_changed"] is None else bool(row["content_changed"])}
            for row in rows
        ]

def get_recent_decoy_events(limit=20):
    conn = get_connection()

    rows = conn.execute(
        """
        SELECT
            id,
            timestamp,
            service,
            dst_port,
            src_ip,
            src_port,
            payload_preview
        FROM decoy_events
        ORDER BY id DESC
        LIMIT ?
        """,
        (limit,)
    ).fetchall()

    conn.close()

    return {
        "events": [dict(row) for row in rows]
    }


def get_decoy_events_by_ip(src_ip, limit=50):
    conn = get_connection()

    rows = conn.execute(
        """
        SELECT
            id,
            timestamp,
            service,
            dst_port,
            src_ip,
            src_port,
            payload_preview
        FROM decoy_events
        WHERE src_ip = ?
        ORDER BY id DESC
        LIMIT ?
        """,
        (src_ip, limit)
    ).fetchall()

    conn.close()

    return {
        "src_ip": src_ip,
        "events": [dict(row) for row in rows]
    }


def get_decoy_statistics():
    conn = get_connection()

    total = conn.execute(
        "SELECT COUNT(*) FROM decoy_events"
    ).fetchone()[0]

    unique_ips = conn.execute(
        "SELECT COUNT(DISTINCT src_ip) FROM decoy_events"
    ).fetchone()[0]

    by_service = conn.execute(
        """
        SELECT service, COUNT(*) AS count
        FROM decoy_events
        GROUP BY service
        """
    ).fetchall()

    conn.close()

    return {
        "total_events": total,
        "unique_ips": unique_ips,
        "by_service": [
            {
                "service": row["service"],
                "count": row["count"]
            }
            for row in by_service
        ]
    }

def save_security_event(
    timestamp,
    src_ip,
    category,
    action,
    result,
    detail
):
    conn = get_connection()

    cursor = conn.execute(
        """
        INSERT INTO security_events (
            timestamp,
            src_ip,
            category,
            action,
            result,
            detail
        )
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (
            timestamp,
            src_ip,
            category,
            action,
            result,
            detail,
        )
    )

    conn.commit()
    event_id = cursor.lastrowid
    conn.close()

    return event_id

def increase_monitoring(src_ip: str, reason: str):
    conn = get_connection()

    try:
        current = conn.execute(
            """
            SELECT
                id,
                level,
                active
            FROM monitoring_state
            WHERE src_ip = ?
              AND active = 1
            ORDER BY id DESC
            LIMIT 1
            """,
            (src_ip,),
        ).fetchone()

        if (
            current is not None
            and current["level"] == "enhanced"
            and bool(current["active"]) is True
        ):
            return {
                "id": current["id"],
                "src_ip": src_ip,
                "level": "enhanced",
                "active": True,
                "already_active": True,
            }

        cursor = conn.execute(
            """
            INSERT INTO monitoring_state (
                timestamp,
                src_ip,
                level,
                reason,
                active
            )
            VALUES (
                datetime('now'),
                ?,
                'enhanced',
                ?,
                1
            )
            """,
            (src_ip, reason),
        )

        conn.commit()

        return {
            "id": cursor.lastrowid,
            "src_ip": src_ip,
            "level": "enhanced",
            "active": True,
            "already_active": False,
        }

    finally:
        conn.close()

def get_monitoring_state(src_ip: str):
    conn = get_connection()

    try:
        row = conn.execute(
            """
            SELECT
                id,
                timestamp,
                src_ip,
                level,
                reason,
                active
            FROM monitoring_state
            WHERE src_ip = ?
              AND active = 1
            ORDER BY id DESC
            LIMIT 1
            """,
            (src_ip,),
        ).fetchone()

        if row is None:
            return None

        return {
            "id": row["id"],
            "timestamp": row["timestamp"],
            "src_ip": row["src_ip"],
            "level": row["level"],
            "reason": row["reason"],
            "active": bool(row["active"]),
        }

    finally:
        conn.close()

def was_artifact_applied_for_evidence(
    session_id: str,
    artifact_name: str,
    evidence_fingerprint: str,
) -> bool:
    conn = get_connection()

    try:
        expected_result = (
            f"updated:{artifact_name}:"
            f"{evidence_fingerprint}"
        )

        cursor = conn.execute(
            """
            SELECT id
            FROM deception_events
            WHERE session_id = ?
              AND action = 'update_artifact'
              AND result = ?
            LIMIT 1
            """,
            (
                session_id,
                expected_result,
            ),
        )

        return cursor.fetchone() is not None

    finally:
        conn.close()


def _ensure_agent_runs_table(conn):
    conn.execute("""
        CREATE TABLE IF NOT EXISTS agent_runs (
            run_id TEXT PRIMARY KEY,
            session_id TEXT,
            status TEXT NOT NULL
                CHECK(status IN ('processing', 'completed', 'failed')),
            detail TEXT,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            completed_at TEXT
        )
    """)


def set_agent_run_status(
    run_id: str,
    status: str,
    session_id: str = None,
    detail: str = None,
):
    if status not in {"processing", "completed", "failed"}:
        raise ValueError(f"Invalid agent status: {status}")

    conn = get_connection()

    try:
        _ensure_agent_runs_table(conn)
        now = datetime.now(timezone.utc).isoformat()

        conn.execute("""
            INSERT INTO agent_runs (
                run_id, session_id, status, detail,
                created_at, updated_at, completed_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(run_id) DO UPDATE SET
                session_id = COALESCE(
                    excluded.session_id, agent_runs.session_id
                ),
                status = excluded.status,
                detail = excluded.detail,
                updated_at = excluded.updated_at,
                completed_at = excluded.completed_at
        """, (
            run_id,
            session_id,
            status,
            detail,
            now,
            now,
            now if status in {"completed", "failed"} else None,
        ))

        conn.commit()

        row = conn.execute(
            "SELECT * FROM agent_runs WHERE run_id = ?",
            (run_id,),
        ).fetchone()

        return dict(row)

    finally:
        conn.close()


def get_agent_run_status(run_id: str):
    conn = get_connection()

    try:
        _ensure_agent_runs_table(conn)

        row = conn.execute(
            "SELECT * FROM agent_runs WHERE run_id = ?",
            (run_id,),
        ).fetchone()

        if row:
            return dict(row)

        marker = f"echo {run_id}_CHAIN_COMPLETE"

        row = conn.execute(
            """
            SELECT session_id
            FROM commands
            WHERE command = ?
            LIMIT 1
            """,
            (marker,),
        ).fetchone()

        if row:
            return {
                "run_id": run_id,
                "session_id": row["session_id"],
                "status": "pending",
                "detail": None,
                "created_at": None,
                "updated_at": None,
                "completed_at": None,
            }

        return None

    finally:
        conn.close()
