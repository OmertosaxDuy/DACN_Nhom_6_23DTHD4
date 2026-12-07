import time

from parser.cowrie_parser import load_events, normalize_event
from database.db import init_db
from database.repository import (
    save_event,
    save_command,
    save_login,
    start_session,
    update_session_login,
    close_session,
)

LOG_FILES = (
    "/cowrie-data/log/cowrie/cowrie.json",
    "/ssh-decoy-data/log/cowrie/cowrie.json",
)


def ingest_once(log_file):
    try:
        raw_events = load_events(log_file)
    except FileNotFoundError:
        return

    for raw_event in raw_events:
        event = normalize_event(raw_event)

        is_new = save_event(event)

        if not is_new:
            continue

        event_type = event["event_type"]

        if event_type == "connection":
            start_session(event)

        elif event_type == "login_success":
            save_login(event, True)
            update_session_login(event)

        elif event_type == "login_failed":
            save_login(event, False)

        elif event_type == "command":
            save_command(event)

        elif event_type == "session_end":
            close_session(event)

def main():
    init_db()

    print("Data pipeline started...", flush=True)

    while True:
        try:
            for log_file in LOG_FILES:
                ingest_once(log_file)
        except Exception as e:
            print("Ingestion error:", e, flush=True)

        time.sleep(2)


if __name__ == "__main__":
    main()
