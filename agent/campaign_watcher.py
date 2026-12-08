"""Campaign-scoped watcher; routing writes remain disabled."""
import argparse
import re
import subprocess
from unittest.mock import patch

import agent.test_hybrid_agent as agent
import agent.realtime_agent as watcher
from agent.campaign_binding import find_campaign_session


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--execute", action="store_true",
                        help="Allow bounded updates to the three lab decoys")
    args = parser.parse_args()

    status = subprocess.run(
        ["systemctl", "is-active", "cyber-realtime-agent.service"],
        capture_output=True, text=True,
    )
    if status.stdout.strip() != "inactive":
        raise ValueError("Stop the background watcher first")

    src_ip = "192.168.255.130"
    session_id = find_campaign_session(src_ip, args.run_id)
    print(f"[BOUND] run_id={args.run_id} session={session_id}", flush=True)
    print(f"[MODE] execute={args.execute}; routing writes disabled", flush=True)

    allowed = {"cloud_keys", "db_config", "backup_credentials"}
    attempted = set()
    original_post = agent.api_post
    original_content = agent.build_deception_content
    expected_content = {}

    def capture_content(artifact, sid):
        content = original_content(artifact, sid)
        expected_content[(artifact, sid)] = content
        return content
    original_events = watcher.get_session_events
    guard_errors = []

    def require(condition, message):
        if not condition:
            guard_errors.append(message)
            raise AssertionError(message)

    def campaign_events(sid):
        require(sid == session_id, "Different session blocked")
        events = original_events(sid)
        if watcher.session_has_ended(events):
            print("[CAMPAIGN CLOSED] Stopping watcher", flush=True)
            raise KeyboardInterrupt
        return events

    def guarded_post(endpoint, payload):
        require(args.execute, "Writes disabled")
        require(endpoint == "/deception-actions/update-artifact",
                "Unexpected API endpoint")
        require(payload.get("session_id") == session_id,
                "Different session update blocked")
        artifact = payload.get("artifact_name")
        require(artifact in allowed, "Unexpected artifact")
        content = expected_content.pop((artifact, session_id), None)
        require(content is not None and payload.get("content") == content,
                "Unexpected artifact content")
        fingerprint = payload.get("evidence_fingerprint")
        require(isinstance(fingerprint, str)
                and re.fullmatch(r"[0-9a-f]{16}", fingerprint) is not None,
                "Invalid fingerprint")
        key = (artifact, fingerprint)
        require(key not in attempted, "Repeated update fingerprint blocked")
        require(len(attempted) < 12, "Test update budget reached")
        campaign_events(session_id)
        attempted.add(key)
        print("[GUARD] Allowed update:", key, flush=True)
        return original_post(endpoint, payload)

    def pinned_session(_src_ip):
        return {"session_id": session_id}

    def preview_routing(**kwargs):
        print("[TEST] Routing write skipped:", kwargs, flush=True)

    def preview_status(**kwargs):
        print("[TEST] Run-status write skipped:", kwargs, flush=True)
        return {}

    def blocked_post(*args, **kwargs):
        require(False, "Unexpected watcher POST")

    original_cycle = watcher.run_agent_cycle

    def campaign_cycle(src_ip, preferred_session_id=None):
        require(preferred_session_id == session_id, "Different campaign cycle blocked")
        return original_cycle(src_ip, preferred_session_id=session_id)

    agent.EXECUTE_ACTIONS = args.execute
    with (
        patch.object(watcher, "run_agent_cycle", new=campaign_cycle),
        patch.object(agent, "api_post", new=guarded_post),
        patch.object(agent, "build_deception_content", new=capture_content),
        patch.object(watcher, "get_latest_session", new=pinned_session),
        patch.object(watcher, "get_session_events", new=campaign_events),
        patch.object(watcher, "api_post", new=blocked_post),
        patch.object(watcher, "update_routing_state", new=preview_routing),
        patch.object(watcher, "update_agent_run_status", new=preview_status),
    ):
        watcher.main()

    return 2 if guard_errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
