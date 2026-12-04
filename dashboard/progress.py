"""Small local status records shared by the host Agent and dashboard."""
import json
import os
from contextlib import contextmanager
from datetime import datetime, timezone
from ipaddress import ip_address
from pathlib import Path
from tempfile import NamedTemporaryFile

PROGRESS_DIR = Path(__file__).resolve().parents[1] / "var" / "dashboard" / "progress"


def _path(src_ip):
    return PROGRESS_DIR / f"{ip_address(src_ip).packed.hex()}.json"


def read_progress(src_ip):
    try:
        data = json.loads(_path(src_ip).read_text(encoding="utf-8"))
        if isinstance(data, dict) and data.get("status") in {"running", "completed", "error"}:
            return data
    except (OSError, ValueError):
        pass
    return None


def _write_progress(src_ip, session_id, status, started_at):
    temporary = None
    try:
        target = _path(src_ip)
        target.parent.mkdir(parents=True, exist_ok=True, mode=0o750)
        with NamedTemporaryFile(mode="w", encoding="utf-8", dir=target.parent, delete=False) as stream:
            temporary = Path(stream.name)
            json.dump({
                "session_id": session_id,
                "status": status,
                "started_at": started_at,
                "updated_at": datetime.now(timezone.utc).isoformat(),
            }, stream)
        temporary.chmod(0o640)
        os.replace(temporary, target)
    except (OSError, ValueError):
        print("[DASHBOARD] Could not persist analysis progress", flush=True)
    finally:
        if temporary is not None:
            try:
                temporary.unlink(missing_ok=True)
            except OSError:
                pass


@contextmanager
def track_analysis(src_ip, session_id):
    started_at = datetime.now(timezone.utc).isoformat()
    _write_progress(src_ip, session_id, "running", started_at)
    try:
        yield
    except BaseException:
        _write_progress(src_ip, session_id, "error", started_at)
        raise
    else:
        _write_progress(src_ip, session_id, "completed", started_at)
