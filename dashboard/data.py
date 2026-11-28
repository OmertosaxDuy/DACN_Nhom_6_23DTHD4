"""Read-only API client and bounded local telemetry readers."""
import ipaddress
import json
import subprocess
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


def latest_gateway_route(src_ip):
    try:
        result = subprocess.run(
            ["journalctl", "-b", "-u", "cyber-gateway.service", "-n", "400",
             "-o", "cat", "--no-pager"],
            capture_output=True, text=True, timeout=2, check=True,
        )
    except (OSError, subprocess.SubprocessError):
        return {}

    prefix = "[ROUTE_EVENT] "
    for line in reversed(result.stdout.splitlines()):
        if not line.startswith(prefix):
            continue
        try:
            event = json.loads(line[len(prefix):])
        except ValueError:
            continue
        if (
            isinstance(event, dict)
            and event.get("src_ip") == src_ip
            and event.get("route") in {"allow_normal", "route_to_honeypot"}
        ):
            return event
    return {}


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
