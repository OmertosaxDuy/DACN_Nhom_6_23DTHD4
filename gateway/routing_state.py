import fcntl
import json
import os
import tempfile
import time
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from stat import S_IMODE


STATE_FILE = Path("gateway/routing_state.json")
HONEYPOT_HOLD_SECONDS = 300

DEFAULT_STATE = {
    "last_session_id": None,
    "risk_score": 0,
    "risk_level": "low",
    "route": "allow_normal",
}


def load_all_states() -> dict:
    try:
        states = json.loads(STATE_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return states if isinstance(states, dict) else {}


@contextmanager
def _state_write_lock():
    with STATE_FILE.with_suffix(".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        yield


def _save_states(states: dict) -> None:
    try:
        mode = S_IMODE(STATE_FILE.stat().st_mode)
    except FileNotFoundError:
        mode = 0o644

    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", dir=STATE_FILE.parent, delete=False
    ) as output:
        temporary_path = Path(output.name)
        try:
            json.dump(states, output, indent=2, ensure_ascii=False)
            output.close()
            os.chmod(temporary_path, mode)
            temporary_path.replace(STATE_FILE)
        finally:
            temporary_path.unlink(missing_ok=True)


def _active_sessions(state: dict) -> set[str]:
    sessions = state.get("active_honeypot_sessions")
    if not isinstance(sessions, list):
        return set()
    return {session_id for session_id in sessions if isinstance(session_id, str)}


def _hold_until(state: dict) -> float:
    value = state.get("honeypot_until", 0)
    return value if isinstance(value, (int, float)) else 0


def _honeypot_is_held(state: dict, now: float) -> bool:
    return state.get("route") == "route_to_honeypot" and (
        bool(_active_sessions(state)) or _hold_until(state) > now
    )


def get_routing_state(src_ip: str) -> dict:
    state = load_all_states().get(src_ip)
    if not isinstance(state, dict):
        return DEFAULT_STATE.copy()
    if state.get("route") == "route_to_honeypot" and not _honeypot_is_held(state, time.time()):
        return DEFAULT_STATE.copy()
    return {**DEFAULT_STATE, **state}


def update_routing_state(
    src_ip: str,
    session_id: str | None,
    risk_score: int,
    risk_level: str,
    route: str,
    *,
    session_is_open: bool = False,
) -> dict:
    """Store an IP routing decision and return the effective persisted state."""
    with _state_write_lock():
        states = load_all_states()
        now = time.time()
        current = states.get(src_ip)
        if not isinstance(current, dict):
            current = {}

        if route != "route_to_honeypot" and _honeypot_is_held(current, now):
            return current

        state = {
            "last_session_id": session_id,
            "risk_score": risk_score,
            "risk_level": risk_level,
            "route": route,
        }
        if route == "route_to_honeypot":
            active = _active_sessions(current)
            if session_id and session_is_open:
                active.add(session_id)
            state["active_honeypot_sessions"] = sorted(active)
            state["honeypot_until"] = now + HONEYPOT_HOLD_SECONDS

        states[src_ip] = state
        _save_states(states)
        return state


def reconcile_closed_sessions(src_ip: str, sessions: list[dict]) -> None:
    """Release tracked sessions only when Cowrie reports a valid end time."""
    observed_ends = {}
    for session in sessions:
        session_id = session.get("session_id")
        end_time = session.get("end_time")
        if not isinstance(session_id, str) or not isinstance(end_time, str):
            continue
        try:
            end = datetime.fromisoformat(end_time.replace("Z", "+00:00"))
        except ValueError:
            continue
        if end.tzinfo is None:
            end = end.replace(tzinfo=timezone.utc)
        observed_ends[session_id] = end.timestamp()

    if not observed_ends:
        return

    with _state_write_lock():
        states = load_all_states()
        state = states.get(src_ip)
        if not isinstance(state, dict) or state.get("route") != "route_to_honeypot":
            return

        active = _active_sessions(state)
        closed = active.intersection(observed_ends)
        if not closed:
            return

        remaining = active - closed
        state["active_honeypot_sessions"] = sorted(remaining)
        if not remaining:
            latest_close = max(observed_ends[session_id] for session_id in closed)
            state["honeypot_until"] = max(
                _hold_until(state),
                min(latest_close, time.time()) + HONEYPOT_HOLD_SECONDS,
            )
        _save_states(states)
