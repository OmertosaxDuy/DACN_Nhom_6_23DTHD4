"""Read-only API client and bounded local telemetry readers."""
import ipaddress
import json
import subprocess
import sys
from datetime import datetime, timezone, timedelta
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlparse
from urllib.request import Request, build_opener, HTTPRedirectHandler

ROOT = Path(__file__).resolve().parents[1]


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class API:
    def __init__(self, base_url, key):
        parsed = urlparse(base_url)
        if parsed.scheme not in {"http", "https"} or not parsed.hostname or parsed.username or parsed.password or parsed.query or parsed.fragment:
            raise ValueError("Địa chỉ API không hợp lệ")
        self.url = base_url.rstrip("/")
        self.key = key

    def get(self, path):
        request = Request(self.url + path, headers={"X-API-Key": self.key})
        try:
            with build_opener(NoRedirect).open(request, timeout=5) as response:
                data = response.read(8 * 1024 * 1024 + 1)
                if len(data) > 8 * 1024 * 1024:
                    raise ValueError("Phản hồi API vượt giới hạn hiển thị")
                return json.loads(data)
        except HTTPError as error:
            raise ValueError(f"API trả HTTP {error.code}") from None
        except (URLError, TimeoutError, json.JSONDecodeError):
            raise ValueError("Không đọc được dữ liệu API; kiểm tra kết nối và dịch vụ") from None


def segment(value):
    return quote(str(value), safe="")


def valid_ip(value):
    return str(ipaddress.ip_address(value.strip()))


def observed_ip_rows(sessions):
    """Group actual telemetry by validated source IP, most recent activity first."""
    if not isinstance(sessions, list):
        raise ValueError("Danh sách phiên API không hợp lệ")
    groups = {}
    for session in sessions:
        if not isinstance(session, dict) or not isinstance(session.get("src_ip"), str):
            continue
        try:
            ip = valid_ip(session["src_ip"])
        except ValueError:
            continue
        if not session.get("session_id"):
            continue
        row = groups.setdefault(ip, {"src_ip": ip, "sessions": 0, "open_sessions": 0,
                                    "latest_activity": "", "latest_start": ""})
        row["sessions"] += 1
        row["open_sessions"] += int(not session.get("end_time"))
        start = str(session.get("start_time") or "")
        activity = max(start, str(session.get("end_time") or ""))
        row["latest_start"] = max(row["latest_start"], start)
        row["latest_activity"] = max(row["latest_activity"], activity)
    return sorted(groups.values(), key=lambda row: (row["latest_activity"], row["latest_start"],
                                                    row["src_ip"]), reverse=True)


def local_cycles(session_id=None, src_ip=None, limit=100):
    rows = []
    for name in ("cycles.jsonl.3", "cycles.jsonl.2", "cycles.jsonl.1", "cycles.jsonl"):
        path = ROOT / "var/dashboard" / name
        if not path.exists():
            continue
        try:
            # Skip a partial first line if reading the tail of an oversized file.
            with path.open("rb") as stream:
                size = path.stat().st_size
                if size > 6 * 1024 * 1024:
                    stream.seek(size - 6 * 1024 * 1024)
                    stream.readline()
                lines = stream.read(6 * 1024 * 1024).splitlines()
            for line in lines:
                try:
                    row = json.loads(line)
                    if not isinstance(row, dict) or row.get("schema") != "dacn-cycle-v1":
                        continue
                    if session_id and row.get("session_id") != session_id:
                        continue
                    if src_ip and row.get("src_ip") != src_ip:
                        continue
                    rows.append(row)
                except (ValueError, UnicodeError):
                    continue
        except OSError:
            continue
    return sorted(rows, key=lambda item: item.get("timestamp", ""))[-limit:]


ROUTE_LABELS = {
    "allow_normal": "Normal",
    "route_to_decoy": "SSH Decoy",
    "route_to_honeypot": "Cowrie Honeypot",
}


def recent_gateway_connections(src_ip=None, *, include_closes=False):
    """Read the most recent Gateway events in reverse journal order."""
    try:
        result = subprocess.run(
            ["journalctl", "-b", "-u", "cyber-gateway.service", "-n", "400",
             "-o", "cat", "--no-pager"],
            capture_output=True, text=True, timeout=2, check=True,
        )
    except (OSError, subprocess.SubprocessError):
        return []

    events = []
    prefixes = ("[ROUTE_EVENT] ", "[ROUTE_CLOSE] ") if include_closes else ("[ROUTE_EVENT] ",)
    for line in reversed(result.stdout.splitlines()):
        if not line.startswith(prefixes):
            continue
        try:
            event = json.loads(line.partition(" ")[2])
        except ValueError:
            continue
        if not isinstance(event, dict):
            continue
        source, route = event.get("src_ip"), event.get("route")
        if not isinstance(source, str) or not source or not isinstance(route, str):
            continue
        if route in ROUTE_LABELS and (src_ip is None or source == src_ip):
            events.append(event)
    return events


def gateway_open_sockets(port=2223):
    """Return established IPv4 socket (peer, inode) pairs for the Gateway listener."""
    sockets = set()
    try:
        with Path("/proc/net/tcp").open(encoding="ascii") as table:
            next(table, None)
            for line in table:
                fields = line.split()
                if len(fields) < 10 or fields[3] != "01":
                    continue
                if int(fields[1].rsplit(":", 1)[1], 16) != port:
                    continue
                address = fields[2].split(":", 1)[0]
                peer = ipaddress.IPv4Address(int(address, 16).to_bytes(4, sys.byteorder))
                inode = int(fields[9])
                sockets.add((str(peer), inode))
    except (OSError, ValueError, IndexError):
        return None
    return sockets


def gateway_route_cards(events, sockets):
    """Summarize each route from newest-first Gateway events and live TCP sockets."""
    counts = dict.fromkeys(ROUTE_LABELS, 0)
    live_ips = {route: set() for route in ROUTE_LABELS}
    latest = {}
    matched = set()
    closed = {
        event["connection_id"] for event in events
        if event.get("status") == "disconnected" and event.get("connection_id")
    }
    for event in events:
        route = event["route"]
        if route not in counts or event.get("status") == "disconnected":
            continue
        latest.setdefault(route, event)
        key = (event["src_ip"], event.get("socket_inode"))
        if (sockets is not None and event.get("status") == "connected"
                and event.get("connection_id") not in closed and key in sockets and key not in matched):
            counts[route] += 1
            live_ips[route].add(event["src_ip"])
            matched.add(key)
    pending_ips = {ip for ip, _ in sockets - matched} if sockets is not None else set()
    return counts, live_ips, latest, pending_ips


def gateway_route_summary(src_ip, events):
    routes = {}
    for event in events:
        route, trust = event["route"], event.get("source_trust")
        if route == "allow_normal" and trust == "trusted":
            routes.setdefault("normal", event)
        elif route == "route_to_decoy" and trust in ("unrecognized", "unconfigured"):
            routes.setdefault("decoy", event)
        elif route == "route_to_honeypot" and trust in ("unrecognized", "unconfigured"):
            routes.setdefault("honeypot", event)
        else:
            continue
        if event["src_ip"] == src_ip:
            routes.setdefault("selected", event)
        if len(routes) == 4:
            break
    return routes


def latest_gateway_routes(src_ip):
    return gateway_route_summary(src_ip, recent_gateway_connections())


def event_timestamp(value):
    if not isinstance(value, str):
        return None
    try:
        when = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if when.tzinfo is None:
        when = when.replace(tzinfo=timezone.utc)
    return when.timestamp()


def active_demo_route(src_ip, events, pin_state):
    """Predict the next lab route and find its latest connection in this phase."""
    if pin_state is None:
        return None, None, None

    selected = [event for event in events if event["src_ip"] == src_ip]
    if selected and selected[0]["route"] == "allow_normal":
        return "normal", selected[0], None

    pinned_at = pin_state.get("pinned_at")
    kind = "honeypot" if pinned_at is not None else "decoy"
    since = pinned_at if kind == "honeypot" else (pin_state.get("reset_at") or None)
    route = "route_to_honeypot" if kind == "honeypot" else "route_to_decoy"
    for event in selected:
        if event["route"] != route:
            continue
        if kind == "honeypot" and event.get("reason") != "agent_pin":
            continue
        if since is not None:
            when = event_timestamp(event.get("timestamp"))
            if when is None or when < since:
                continue
        return kind, event, since
    return kind, None, since


def current_demo_sessions(sessions, kind, connection, since, pin_session_id):
    if kind not in ("decoy", "honeypot") or not connection:
        return []
    recent = []
    for session in sessions:
        if kind == "honeypot" and session.get("session_id") == pin_session_id:
            continue
        if since is not None:
            when = event_timestamp(session.get("start_time"))
            if when is None or when < since:
                continue
        recent.append(session)
    return recent


def pin_route_evidence(src_ip, pinned_at, events):
    """Find Decoy before and a successful pinned Honeypot connection after."""
    decoy = honeypot = None
    decoy_time = float("-inf")
    honeypot_time = float("inf")
    for event in events:
        if event["src_ip"] != src_ip or event.get("status") != "connected":
            continue
        when = event_timestamp(event.get("timestamp"))
        if when is None:
            continue
        if event["route"] == "route_to_decoy" and decoy_time < when <= pinned_at:
            decoy, decoy_time = event, when
        elif (event["route"] == "route_to_honeypot" and event.get("reason") == "agent_pin"
              and pinned_at <= when < honeypot_time):
            honeypot, honeypot_time = event, when
    return decoy, honeypot


def pin_analysis_evidence(pin, decoy, cycles):
    """Choose the last cycle for the pinned session in the observed time window."""
    first = event_timestamp(decoy.get("timestamp")) if decoy else None
    candidates = []
    for cycle in cycles:
        if cycle.get("session_id") != pin["session_id"] or cycle.get("src_ip") != pin["src_ip"]:
            continue
        when = event_timestamp(cycle.get("timestamp"))
        if when is None or when > pin["pinned_at"] or (first is not None and when < first):
            continue
        if (cycle.get("decision") or {}).get("route") == "route_to_honeypot":
            candidates.append((when, cycle))
    return max(candidates, key=lambda item: item[0])[1] if candidates else None


def connection_rows(events, sockets):
    """Pair start/close by ID while retaining legacy connection records."""
    opened, closed = {}, {}
    for event in events:
        connection_id = event.get("connection_id")
        if isinstance(connection_id, str) and connection_id:
            by_id = closed if event.get("status") == "disconnected" else opened
            by_id.setdefault(connection_id, event)

    rows, seen = [], set()
    for entry in events:
        connection_id = entry.get("connection_id")
        if isinstance(connection_id, str) and connection_id:
            if connection_id in seen:
                continue
            seen.add(connection_id)
            start, end = opened.get(connection_id), closed.get(connection_id)
        else:
            if entry.get("status") == "disconnected":
                continue
            start, end = entry, None
        event = start if start is not None else end
        status = event.get("status")
        socket_inode = event.get("socket_inode")
        key = (event["src_ip"], socket_inode)
        if end is not None:
            tcp = "Đã ngắt kết nối"
        elif status == "connected":
            if sockets is None or not socket_inode:
                tcp = "Đã kết nối · chưa rõ lúc ngắt"
            else:
                tcp = "Đang kết nối" if key in sockets else "Không còn TCP · chưa có giờ ngắt"
        else:
            tcp = {"backend_error": "Lỗi kết nối", "setup_failed": "Lỗi thiết lập"}.get(status, "Chưa rõ")
        rows.append({
            "Giờ vào (VN)": display_time(start.get("timestamp") if start is not None else None),
            "Giờ ngắt (VN)": display_time(end.get("timestamp") if end is not None else None),
            "IP nguồn": event["src_ip"],
            "Cổng nguồn": event.get("src_port"),
            "Tuyến": ROUTE_LABELS[event["route"]],
            "Đích": event.get("backend") or "—",
            "TCP": tcp,
            "Lý do": {
                "source_ip_trusted": "IP tin cậy",
                "source_ip_not_trusted": "IP ngoài danh sách tin cậy",
                "agent_pin": "IP đang được ghim",
                "pin_state_unavailable": "Không đọc được trạng thái ghim",
            }.get(event.get("reason"), event.get("reason") or "—"),
        })
    return rows


def service_status(unit):
    if unit not in {"cyber-gateway.service", "cyber-realtime-agent.service"}:
        return "unknown"
    try:
        result = subprocess.run(["systemctl", "is-active", unit],
                                capture_output=True, text=True, timeout=2)
        return result.stdout.strip() or "unknown"
    except (OSError, subprocess.TimeoutExpired):
        return "unknown"


def display_time(value):
    if not value:
        return "—"
    try:
        date = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        if date.tzinfo is None:
            date = date.replace(tzinfo=timezone.utc)
        return date.astimezone(timezone(timedelta(hours=7))).strftime("%d/%m %H:%M:%S")
    except ValueError:
        return str(value)


def history_rows(events):
    output = []
    for item in events:
        result = str(item.get("result", ""))
        parts = result.split(":")
        output.append({"Thời gian (VN)": display_time(item.get("timestamp")),
            "Hành động": item.get("action"),
            "Artifact": parts[1] if len(parts) == 3 and parts[0] == "updated" else "—",
            "Fingerprint": parts[2] if len(parts) == 3 and parts[0] == "updated" else "—",
            "Kết quả API": result})
    return output


def artifact_session_timeline(event, sessions):
    changed_at = event_timestamp(event.get("timestamp"))
    if changed_at is None:
        return []
    trigger = event.get("session_id")
    ordered = sorted(
        (row for row in sessions if event_timestamp(row.get("start_time")) is not None),
        key=lambda row: event_timestamp(row["start_time"]),
    )
    before = [row for row in ordered if event_timestamp(row["start_time"]) <= changed_at]
    after = [row for row in ordered if event_timestamp(row["start_time"]) > changed_at]
    nearby = {row.get("session_id") for row in before[-4:] + after[:4]}

    entries = [(changed_at, {
        "Giờ Việt Nam": display_time(event["timestamp"]),
        "Sự kiện": "Tool API cập nhật tệp mồi",
        "Phiên Cowrie": trigger or "—",
    })]
    for row in ordered:
        session = row.get("session_id")
        if not session or (session != trigger and session not in nearby):
            continue
        start, end = row["start_time"], row.get("end_time")
        started_at, ended_at = event_timestamp(start), event_timestamp(end)
        label = "Mở phiên kích hoạt" if session == trigger else "Mở phiên Cowrie"
        entries.append((started_at, {
            "Giờ Việt Nam": display_time(start), "Sự kiện": label, "Phiên Cowrie": session,
        }))
        if ended_at is not None:
            entries.append((ended_at, {
                "Giờ Việt Nam": display_time(end), "Sự kiện": "Đóng phiên Cowrie", "Phiên Cowrie": session,
            }))

    return [row for _, row in sorted(entries, key=lambda entry: entry[0])]
