"""Local, bounded JSONL records. Logging failure never blocks agent actions."""
import fcntl
import json
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parents[1] / "var/dashboard"
MAX_BYTES = 5 * 1024 * 1024


def summarize(result, src_ip, observation_seconds=None, analysis_seconds=None):
    observation = result.get("observation") or {}
    analysis = result.get("analysis") or {}
    decision = result.get("decision") or {}
    action = result.get("action_result") or {}
    commands = []
    counts = dict(rule=0, llm=0, cache=0, unknown=0)
    for item in analysis.get("command_analysis", []):
        row = {key: item.get(key) for key in (
            "command", "behaviors", "suspicious", "confidence", "reason",
            "classification_source", "cache_hit")}
        if "reason_original" in item:
            row["reason_original"] = item["reason_original"]
        if isinstance(item.get("context_analysis"), dict):
            row["context_analysis"] = item["context_analysis"]
        source = row["classification_source"]
        bucket = ("cache" if row["cache_hit"] is True else
                  "rule" if source in {"literal_echo_rule", "known_decoy_read_rule",
                                       "direct_download_rule", "direct_execution_rule",
                                       "relative_decoy_name_rule", "literal_tmp_write_rule"} else
                  "llm" if source == "llm" else "unknown")
        if bucket == "unknown" and source == "inventory_rule":
            bucket = "rule"
        row["display_source"] = bucket
        counts[bucket] += 1
        commands.append(row)
    return {
        "schema": "dacn-cycle-v1", "cycle_id": uuid.uuid4().hex,
        "timestamp": datetime.now(timezone.utc).isoformat(), "src_ip": src_ip,
        "session_id": observation.get("sessions", {}).get("latest_root_session_id"),
        "observation_seconds": observation_seconds, "analysis_seconds": analysis_seconds,
        "model_response": result.get("model_response"),
        "commands": commands, "source_counts": counts,
        "context_coverage": analysis.get("context_coverage"),
        "decision": {key: decision.get(key) for key in (
            "risk_level", "risk_score", "route", "behavior", "evidence",
            "recommended_action", "action_params", "reason")},
        "execution": {
                      "artifacts": [
                          {"artifact_name": item["artifact_name"], "status": item["status"],
                           "action": item.get("action"),
                           "api_call": item.get("api_call"),
                           "event_id": (item.get("result") or {}).get("event_id")}
                          for item in action.get("artifact_results", [])
                      ],
                      "status": action.get("status", "not_executed"),
                      "api_call": action.get("api_call"),
                      "monitoring_id": ((action.get("result") or {}).get("result") or {}).get("id") if action.get("action") == "increase_monitoring" else None,
                      "action": action.get("action"),
                      "artifact_name": action.get("artifact_name"),
                      "session_id": (action.get("result") or {}).get("session_id"),
                      "event_id": (action.get("result") or {}).get("event_id")},
    }


def record_cycle(result, src_ip, observation_seconds=None, analysis_seconds=None):
    try:
        row = summarize(result, src_ip, observation_seconds, analysis_seconds)
        DATA_DIR.mkdir(parents=True, exist_ok=True, mode=0o700)
        lock_fd = os.open(DATA_DIR / ".lock", os.O_CREAT | os.O_RDWR, 0o600)
        with os.fdopen(lock_fd, "a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            path = DATA_DIR / "cycles.jsonl"
            if path.exists() and path.stat().st_size >= MAX_BYTES:
                for index in (2, 1):
                    old = DATA_DIR / f"cycles.jsonl.{index}"
                    if old.exists():
                        old.replace(DATA_DIR / f"cycles.jsonl.{index + 1}")
                path.replace(DATA_DIR / "cycles.jsonl.1")
            fd = os.open(path, os.O_CREAT | os.O_WRONLY | os.O_APPEND, 0o600)
            with os.fdopen(fd, "a", encoding="utf-8") as output:
                output.write(json.dumps(row, ensure_ascii=False) + "\n")
    except Exception:
        print("[DASHBOARD] Could not persist cycle telemetry", flush=True)
    return result
