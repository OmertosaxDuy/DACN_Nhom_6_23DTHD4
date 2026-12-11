"""Summarize existing lab sessions and independent observer measurements."""

import argparse
import csv
import math
import statistics
import sys
from pathlib import Path

MODES = ("static", "adaptive")
OBSERVATION_FIELDS = (
    "session_id", "recognition", "recognition_evidence", "response_latency_ms",
)
DEFAULT_SESSIONS = Path(__file__).resolve().parent / "results" / "static_vs_adaptive.csv"


def read_sessions(path):
    sessions = {}
    with path.open(encoding="utf-8-sig", newline="") as source:
        for row in csv.DictReader(source):
            sid = row["session_id"].strip()
            mode = row["mode"].strip().lower()
            if not sid or sid in sessions or mode not in MODES:
                raise ValueError(f"Invalid or duplicate session: {sid!r} ({mode})")
            duration = row.get("ssh_duration_seconds", row.get("duration_seconds", ""))
            sessions[sid] = (mode, number(duration) if duration else None, int(row["command_count"]))
    return sessions


def number(value):
    result = float(value)
    if not math.isfinite(result) or result < 0:
        raise ValueError(f"Invalid measurement: {value!r}")
    return result


def read_observations(path, sessions):
    observations = {}
    with path.open(encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        if not set(OBSERVATION_FIELDS).issubset(reader.fieldnames or []):
            raise ValueError("Observation CSV is missing required columns.")
        for row in reader:
            sid = row["session_id"].strip()
            if sid not in sessions or sid in observations:
                raise ValueError(f"Unknown or duplicate observed session: {sid!r}")
            recognition = row["recognition"].strip().lower() or "unknown"
            evidence = row["recognition_evidence"].strip()
            if recognition not in {"yes", "no", "unknown"} or (recognition == "yes" and not evidence):
                raise ValueError(f"{sid}: use yes/no/unknown and give evidence for yes.")
            latency = row["response_latency_ms"].strip()
            observations[sid] = (recognition, evidence, number(latency) if latency else None)
    return observations


def mean(values, unit=""):
    return f"{statistics.mean(values):.3f}{unit} (n={len(values)})" if values else "chưa đo"


def summarize(sessions, observations):
    for mode in MODES:
        group = [sid for sid, row in sessions.items() if row[0] == mode]
        observed = [observations[sid] for sid in group if sid in observations]
        classified = [row for row in observed if row[0] != "unknown"]
        recognized = sum(row[0] == "yes" for row in classified)
        rate = f"{recognized}/{len(classified)} ({recognized / len(classified):.1%})" if classified else "chưa đo"
        print(f"{mode}: {len(group)} phiên")
        print(f"  Số lệnh trung bình: {mean([sessions[sid][2] for sid in group])}")
        durations = [sessions[sid][1] for sid in group if sessions[sid][1] is not None]
        print(f"  Thời lượng SSH trung bình: {mean(durations, ' s')}")
        print(f"  Tỷ lệ nhận ra bẫy: {rate} · đã đánh giá {len(classified)}/{len(group)}")
        print(f"  Độ trễ phản hồi trung bình: {mean([row[2] for row in observed if row[2] is not None], ' ms')}")
        for sid in group:
            recognition, evidence, _ = observations.get(sid, ("unknown", "", None))
            if recognition == "yes":
                print(f"  Phiên nhận ra bẫy {sid}: {evidence}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sessions", type=Path, default=DEFAULT_SESSIONS)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--observations", type=Path)
    mode.add_argument("--template", action="store_true", help="Print an empty observation CSV.")
    args = parser.parse_args()
    try:
        sessions = read_sessions(args.sessions)
        if args.template:
            writer = csv.DictWriter(sys.stdout, fieldnames=OBSERVATION_FIELDS)
            writer.writeheader()
            writer.writerows({"session_id": sid} for sid in sessions)
            return
        observations = read_observations(args.observations, sessions) if args.observations else {}
        summarize(sessions, observations)
    except (OSError, ValueError, KeyError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
