"""Bind a campaign to its exact, still-open Cowrie session."""
import re
from urllib.parse import quote


def find_campaign_session(src_ip, run_id, fetch=None):
    if not re.fullmatch(r"DACN_[A-F0-9]{12}", run_id):
        raise ValueError("Invalid RUN_ID")

    if fetch is None:
        from agent.test_hybrid_agent import api_get
        fetch = api_get

    marker = f"echo DACN_RUN_ID={run_id}"
    data = fetch(f"/ips/{quote(src_ip, safe='')}/sessions")
    matches = set()

    for session in data["sessions"]:
        session_id = session.get("session_id")
        if not session_id:
            continue
        encoded = quote(str(session_id), safe="")
        rows = fetch(f"/sessions/{encoded}/commands")["commands"]
        if any(row.get("command") == marker for row in rows):
            matches.add(str(session_id))

    if len(matches) != 1:
        raise ValueError(
            f"Expected one session for {run_id}; found {len(matches)}"
        )

    session_id = matches.pop()
    encoded = quote(session_id, safe="")
    events = fetch(f"/sessions/{encoded}/events")["events"]
    if any(event.get("event_type") == "session_end" for event in events):
        raise ValueError(f"Campaign session already ended: {session_id}")

    return session_id
