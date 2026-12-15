import sys
from ipaddress import ip_address
from agent.test_hybrid_agent import agent_setting
import sqlite3
import time
import requests
import traceback
import hashlib
import json
from agent.test_hybrid_agent import (
    TOOL_API_BASE_URL,
    HEADERS,
    REQUEST_TIMEOUT,
    build_observation,
    run_agent_cycle,
)

from dashboard.progress import track_analysis
from gateway.demo_pins import pin_ip

from agent.routing_policy import (
    decide_route,
)

from gateway.routing_state import (
    reconcile_closed_sessions,
    update_routing_state,
)

ATTACKER_IP = str(ip_address(agent_setting("DACN_AGENT_SOURCE_IP", "192.168.255.130")))
POLL_INTERVAL = 2


def api_get(path: str) -> dict:
    response = requests.get(
        f"{TOOL_API_BASE_URL}{path}",
        headers=HEADERS,
        timeout=REQUEST_TIMEOUT,
    )

    response.raise_for_status()
    return response.json()

def api_post(path: str, payload: dict) -> dict:
    response = requests.post(
        f"{TOOL_API_BASE_URL}{path}",
        headers=HEADERS,
        json=payload,
        timeout=REQUEST_TIMEOUT,
    )

    response.raise_for_status()
    return response.json()


def update_agent_run_status(
    run_id: str,
    status: str,
    session_id: str,
    detail: str | None = None,
) -> dict:
    return api_post(
        f"/agent-runs/{run_id}",
        {
            "status": status,
            "session_id": session_id,
            "detail": detail,
        },
    )

def get_sessions_by_ip(src_ip: str) -> list[dict]:
    return api_get(f"/ips/{src_ip}/sessions").get("sessions", [])


def get_session_events(
    session_id: str,
) -> list[dict]:
    data = api_get(
        f"/sessions/{session_id}/events"
    )

    return data.get("events", [])

def get_run_id_from_session(session_id: str) -> str | None:
    data = api_get(
        f"/sessions/{session_id}/commands"
    )

    for item in data.get("commands", []):
        command = str(
            item.get("command") or ""
        ).strip()

        parts = command.split()

        if len(parts) < 2 or parts[0] != "echo":
            continue

        marker = parts[-1].strip("'\"")
        suffix = "_CHAIN_COMPLETE"

        if marker.endswith(suffix):
            run_id = marker[:-len(suffix)]

            if run_id:
                return run_id

    return None

def session_has_ended(
    events: list[dict],
) -> bool:
    return any(
        event.get("event_type") == "session_end"
        for event in events
    )


def count_commands(
    events: list[dict],
) -> int:
    return sum(
        1
        for event in events
        if event.get("event_type") == "command"
    )


def get_last_event_signature(
    events: list[dict],
):
    if not events:
        return None

    latest_event = max(
        events,
        key=lambda event: (
            event.get("timestamp") or ""
        ),
    )

    # event_id không unique.
    # timestamp + event_type + message dùng làm signature.
    return (
        latest_event.get("timestamp"),
        latest_event.get("event_type"),
        latest_event.get("message"),
    )


def main():
    print("=" * 70)
    print(
        "Adaptive Cyber Deception - Realtime Session Watcher"
    )
    print(
         f"Attacker identity: {ATTACKER_IP}"
    )
    print(
        f"Polling interval: {POLL_INTERVAL}s"
    )
    print(
        "Trigger policy: command telemetry changes, including active SSH sessions"
    )
    print("=" * 70)

    watched_session_id = None
    processed_session_id = None
    last_signature = None
    active_run_id = None  
    active_run_session_id = None
    processed_command_signatures = {}
    first_poll = True

    cycle_retry_counts = {}
    cycle_retry_after = {}
    max_cycle_attempts = 3

    def schedule_cycle_retry(key):
        if key is None:
            return
        attempts = cycle_retry_counts.get(key, 0)
        if attempts >= max_cycle_attempts:
            print(
                f"[RETRY LIMIT] session={key[0]} attempts={attempts}; "
                "waiting for changed command telemetry",
                flush=True,
            )
        else:
            delay = min(30, 2 ** attempts)
            cycle_retry_after[key] = time.monotonic() + delay
            print(
                f"[RETRY] session={key[0]} attempt={attempts}; "
                f"next attempt in {delay}s",
                flush=True,
            )

    while True:
        cycle_key = None
        try:
            sessions = get_sessions_by_ip(ATTACKER_IP)
            reconcile_closed_sessions(ATTACKER_IP, sessions)
            latest_session = max(
                (session for session in sessions if session.get("session_id")),
                key=lambda session: session.get("start_time") or "",
                default=None,
            )

            if latest_session is None:
                print(
                    "[WAIT] No attacker session"
                )
                time.sleep(POLL_INTERVAL)
                continue

            session_id = latest_session.get(
                "session_id"
            )

            # Phát hiện một SSH session mới
            if session_id != watched_session_id:
                watched_session_id = session_id

                print()
                print(
                    f"[SESSION] Watching new session: "
                    f"{session_id}"
                )

            # Luôn đọc telemetry của session đang theo dõi
            events = get_session_events(
                session_id
            )
            command_count = count_commands(events)
            # Stable signature of command events only.
            command_rows = sorted(
                json.dumps(event, sort_keys=True, ensure_ascii=False)
                for event in events
                if event.get("event_type") == "command"
            )
            command_signature = hashlib.sha256(
                json.dumps(
                    command_rows, ensure_ascii=False
                ).encode("utf-8")
            ).hexdigest()

            # Only the first snapshot may baseline an already-ended session.
            if first_poll:
                first_poll = False
                if session_has_ended(events):
                    processed_session_id = session_id
                    processed_command_signatures[session_id] = command_signature
                    print(
                        "[INIT] Existing ended session recorded as baseline"
                    )

            signature = get_last_event_signature(
                events
            )
            # Chỉ báo khi telemetry thay đổi
            if (
                signature is not None
                and signature != last_signature
            ):
                
                print(
                    f"[TELEMETRY] "
                    f"session={session_id} "
                    f"events={len(events)} "
                    f"commands={command_count}"
                )

                last_signature = signature

            ended = session_has_ended(
                events
            )

            # Run on new command telemetry, even before session_end.
            # Preserve routing-only handling for ended, commandless sessions.
            if (
                (
                    command_count > 0
                    and processed_command_signatures.get(session_id)
                    != command_signature
                )
                or (
                    ended
                    and command_count == 0
                    and processed_session_id != session_id
                )
            ):
                cycle_key = (session_id, command_signature)
                attempts = cycle_retry_counts.get(cycle_key, 0)
                if (
                    attempts >= max_cycle_attempts
                    or time.monotonic()
                    < cycle_retry_after.get(cycle_key, 0)
                ):
                    time.sleep(POLL_INTERVAL)
                    continue

                cycle_retry_counts[cycle_key] = attempts + 1

                print()
                print(
                    f"[TRIGGER] New command telemetry or commandless session end: "
                    f"{session_id}"
                )

                started = time.perf_counter()
                
                run_id = (
                   get_run_id_from_session(session_id)
                   if command_count > 0
                   else None
                )
        
                if run_id:
                    active_run_id = run_id
                    active_run_session_id = session_id

                    update_agent_run_status(
                        run_id=run_id,
                        status="processing",
                        session_id=session_id,
                        detail="Agent đang phân tích session",
                    )

                    print(
                        f"[AGENT RUN] "
                        f"run_id={run_id} status=processing"
                    )

                if command_count > 0:
                  print(
                     "[TRIGGER] Starting AI analysis..."
                  )

                  with track_analysis(ATTACKER_IP, session_id):
                      agent_result = run_agent_cycle(
                        ATTACKER_IP,
                        preferred_session_id=session_id,
                      )
                      if not isinstance(agent_result, dict):
                          raise RuntimeError(
                              "Agent cycle returned no result; telemetry remains pending"
                          )
                else:
                   print( 
                      "[TRIGGER] No commands; "
                      "skipping full AI analysis"
                   )
                if command_count > 0:
                    decision = agent_result["decision"]
                    facts = agent_result["observation"]["derived_facts"]
                    risk_score = decision["risk_score"]
                    risk_level = decision["routing_risk_level"]
                    route = decision["route"]
                    action_result = agent_result.get("action_result") or {}
                    result_data = action_result.get("result") or {}
                    print(
                        f"[ACTION RESULT] trigger_session={session_id} "
                        f"result_session={result_data.get('session_id', '-')} "
                        f"status={action_result.get('status', 'not_executed')} "
                        f"action={action_result.get('action', '-')} "
                        f"artifact={action_result.get('artifact_name', '-')}"
                    )

                else:
                    observation = build_observation(
                        ATTACKER_IP,
                        preferred_session_id=session_id,
                    )

                    facts = observation.get(
                         "derived_facts",
                         {},
                    )

                    routing = decide_route(
                        facts
                    )

                    risk_score = routing.risk_score
                    risk_level = routing.risk_level
                    route = routing.route

                if facts.get("recent_failed_ssh_attempts", 0) >= 5:
                    print(
                        f"[BRUTE_FORCE] src_ip={ATTACKER_IP} session={session_id} "
                        f"recent_failed_ssh={facts['recent_failed_ssh_attempts']}",
                        flush=True,
                    )

                routing_state = update_routing_state(
                    src_ip=ATTACKER_IP,
                    session_id=session_id,
                    risk_score=risk_score,
                    risk_level=risk_level,
                    route=route,
                    session_is_open=not ended and not latest_session.get("end_time"),
                ) 

                if command_count > 0 and route == "route_to_honeypot" and risk_level == "high":
                    command_rows = (agent_result.get("analysis") or {}).get("command_analysis", [])
                    if any(row.get("suspicious") is True for row in command_rows):
                        try:
                            if pin_ip(ATTACKER_IP, session_id, risk_score, latest_session.get("start_time")):
                                print(f"[DEMO_PIN] src_ip={ATTACKER_IP} session={session_id}", flush=True)
                        except (OSError, sqlite3.Error) as error:
                            print(f"[DEMO_PIN] Could not persist the routing pin: {error}", flush=True)

                if active_run_id:
                   action_status = (
                        action_result.get("status", "not_executed")
                        if command_count > 0
                        else "not_applicable"
                   )

                   artifact_name = (
                        action_result.get("artifact_name", "-")
                        if command_count > 0
                        else "-"
                   )

                   update_agent_run_status(
                        run_id=active_run_id,
                        status="completed",
                        session_id=session_id,
                        detail=(
                              f"risk_score={risk_score}; "
                              f"risk_level={risk_level}; "
                              f"route={route}; "
                              f"action_status={action_status}; "
                              f"artifact_name={artifact_name}"
                        ),
                   )

                   print(
                         f"[AGENT RUN] "
                         f"run_id={active_run_id} status=completed"
                   )

                   active_run_id = None
                   active_run_session_id = None
 
                print(
                    f"[ROUTING STATE] "
                    f"src_ip={ATTACKER_IP} "
                    f"session={session_id} "
                    f"score={routing_state['risk_score']} "
                    f"level={routing_state['risk_level']} "
                    f"route={routing_state['route']} "
                    f"proposed_route={route}"
                )

                elapsed = (
                    time.perf_counter()
                    - started
                )

                processed_session_id = session_id
                processed_command_signatures[session_id] = command_signature
                cycle_retry_counts.pop(cycle_key, None)
                cycle_retry_after.pop(cycle_key, None)

                print()
                print(
                    f"[REALTIME] "
                    f"Completed session "
                    f"{session_id}"
                )

                print(
                    f"[REALTIME] "
                    f"Total cycle latency: "
                    f"{elapsed:.2f}s"
                )

            time.sleep(
                POLL_INTERVAL
            )

        except KeyboardInterrupt:
            print()
            print(
                "Realtime Agent stopped."
            )
            break

        except AssertionError as exc:
            print(
                f"[STOP] Assertion or test guard rejected the cycle: {exc}",
                flush=True,
            )
            traceback.print_exc()
            if active_run_id:
                try:
                    update_agent_run_status(
                        run_id=active_run_id,
                        status="failed",
                        session_id=active_run_session_id,
                        detail=f"AssertionError: {str(exc)[:1500]}",
                    )
                except Exception as status_exc:
                    print(f"[AGENT RUN ERROR] {status_exc}", flush=True)
            break

        except requests.RequestException as exc:
              schedule_cycle_retry(cycle_key)
              if active_run_id:
                 try:
                    update_agent_run_status(
                        run_id=active_run_id,
                        status="failed",
                        session_id=active_run_session_id,
                        detail=f"{type(exc).__name__}: {str(exc)[:1500]}",
                    )
                    print(
                        f"[AGENT RUN] "
                        f"run_id={active_run_id} status=failed"
                    )
                 except Exception as status_exc:
                     print(
                        f"[AGENT RUN ERROR] "
                        f"Cannot update failed status: {status_exc}"
                     )

                 active_run_id = None
                 active_run_session_id = None

              print(f"[Tool API error] {exc}")
              time.sleep(POLL_INTERVAL)


        except Exception as exc:
              schedule_cycle_retry(cycle_key)
              if active_run_id:
                 try:
                    update_agent_run_status(
                        run_id=active_run_id,
                        status="failed",
                        session_id=active_run_session_id,
                        detail=f"{type(exc).__name__}: {str(exc)[:1500]}",
                    )
                    print(
                        f"[AGENT RUN] "
                        f"run_id={active_run_id} status=failed"
                    )
                 except Exception as status_exc:
                        print(
                           f"[AGENT RUN ERROR] "
                           f"Cannot update failed status: {status_exc}"
                        )

                 active_run_id = None
                 active_run_session_id = None

              print(
                f"[Agent error] "
                f"{type(exc).__name__}: {exc}"
              )
              traceback.print_exc()
              time.sleep(POLL_INTERVAL)

if __name__ == "__main__":
    sys.stdout.reconfigure(line_buffering=True)
    main()
