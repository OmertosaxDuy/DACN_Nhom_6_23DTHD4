#!/usr/bin/env bash
# Ubuntu demo launcher. Run as the ordinary user who owns this checkout.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
root=$PWD
python="$root/.venv/bin/python"
services=(cowrie ssh-decoy ssh-decoy-relay data-pipeline tool-api)
units=(cyber-gateway.service cyber-realtime-agent.service)

fail() { printf '%s\n' "$*" >&2; exit 1; }

if [[ $EUID == 0 ]]; then
    fail "Run as your normal Ubuntu user. The launcher requests sudo when needed."
fi

compose() { sudo docker compose --env-file "$root/.env" "$@"; }

require_setup() {
    [[ -f .env && -x "$python" ]] || fail "Run bash scripts/demo_lab.sh setup first."
}

check_units() {
    local unit state transient directory
    for unit in "${units[@]}"; do
        state=$(systemctl show "$unit" -p LoadState --value 2>/dev/null || true)
        [[ "$state" == not-found ]] && continue
        transient=$(systemctl show "$unit" -p Transient --value)
        directory=$(systemctl show "$unit" -p WorkingDirectory --value)
        [[ "$transient" == yes && "$directory" == "$root" ]] ||
            fail "$unit belongs to another installation. Use a clean VM or resolve that service first."
    done
}

start_unit() {
    local unit=$1 module=$2
    if systemctl is-active --quiet "$unit"; then
        return
    fi
    sudo systemd-run --unit="$unit" --collect --uid="$(id -u)" \
        --property="WorkingDirectory=$root" \
        --property="EnvironmentFile=$root/.env" --property=Type=exec \
        "$python" -u -m "$module"
}

case "${1:-}" in
    setup)
        python3 - <<'PY'
from pathlib import Path
from secrets import token_urlsafe

path = Path(".env")
if not path.exists():
    path.touch(mode=0o600, exist_ok=False)
    path.write_text(
        "TOOL_API_BASE_URL=http://127.0.0.1:8000\n"
        f"TOOL_API_KEY={token_urlsafe(24)}\n"
        "OLLAMA_HOST=http://127.0.0.1:11434\n"
        "OLLAMA_MODEL=qwen3:1.7b\n"
        "DACN_AGENT_SOURCE_IP=127.0.0.1\n"
        "DACN_GATEWAY_HOST=127.0.0.1\n"
        "DACN_PREAUTH_TRUSTED_IPS=\n"
        f"DACN_PIN_ADMIN_TOKEN={token_urlsafe(24)}\n",
        encoding="utf-8",
    )
    print("Created .env")
else:
    print("Keeping existing .env")
PY
        python3 -m venv .venv
        "$python" -m pip install -r agent/requirements.txt -r dashboard/requirements.txt
        "$python" - <<'PY'
from secrets import token_urlsafe
from dotenv import dotenv_values, set_key

path = ".env"
values = dotenv_values(path)
defaults = {
    "TOOL_API_BASE_URL": "http://127.0.0.1:8000",
    "OLLAMA_HOST": "http://127.0.0.1:11434",
    "OLLAMA_MODEL": "qwen3:1.7b",
    "DACN_AGENT_SOURCE_IP": "127.0.0.1",
    "DACN_GATEWAY_HOST": "127.0.0.1",
    "DACN_PREAUTH_TRUSTED_IPS": "",
    "DACN_TOOL_API_BIND": "127.0.0.1",
}
for name, value in defaults.items():
    if name not in values or (not values[name] and value):
        set_key(path, name, value, quote_mode="never")
for name in ("TOOL_API_KEY", "DACN_PIN_ADMIN_TOKEN"):
    if not values.get(name) or values[name] == "change-me":
        set_key(path, name, token_urlsafe(24), quote_mode="never")
print("Checked local .env configuration")
PY
        "$python" scripts/init_lab_artifacts.py
        ;;
    start)
        require_setup
        check_units
        sudo -v
        "$python" - <<'PY'
from dotenv import dotenv_values
import requests

env = dotenv_values(".env")
for name in ("TOOL_API_KEY", "OLLAMA_HOST", "OLLAMA_MODEL", "DACN_AGENT_SOURCE_IP"):
    if not env.get(name) or env[name] == "change-me":
        raise SystemExit(f"Configure {name} in .env first.")
try:
    response = requests.get(env["OLLAMA_HOST"].rstrip("/") + "/api/tags", timeout=10)
    response.raise_for_status()
    models = {entry["name"] for entry in response.json()["models"]}
except (requests.RequestException, ValueError, KeyError):
    raise SystemExit("Ollama is unavailable or returned an invalid model list. Check OLLAMA_HOST.")
if env["OLLAMA_MODEL"] not in models:
    raise SystemExit("The configured OLLAMA_MODEL is missing. Pull it on the Ollama host.")
PY
        if [[ -n "$(sudo docker ps --filter 'name=^/dacn-agent$' --format '{{.Names}}')" ]]; then
            fail "The legacy dacn-agent container is running. Use one realtime agent for the demo."
        fi
        compose up -d --build "${services[@]}"
        "$python" - <<'PY'
from dotenv import dotenv_values
from time import monotonic, sleep
import requests

env = dotenv_values(".env")
deadline = monotonic() + 90
while monotonic() < deadline:
    try:
        result = requests.get(
            env["TOOL_API_BASE_URL"].rstrip("/") + "/statistics",
            headers={"X-API-Key": env["TOOL_API_KEY"]}, timeout=3,
        )
        if result.ok:
            print("Tool API ready")
            break
    except requests.RequestException:
        pass
    sleep(2)
else:
    raise SystemExit("Tool API not ready. Inspect docker compose logs tool-api data-pipeline.")
PY
        start_unit cyber-gateway.service gateway.tcp_gateway
        start_unit cyber-realtime-agent.service agent.realtime_agent
        sleep 2
        for unit in "${units[@]}"; do
            systemctl is-active "$unit"
        done
        compose ps
        ;;
    dashboard|routing)
        require_setup
        if [[ $1 == dashboard ]]; then
            exec "$python" -m streamlit run demo_ui.py --server.address 127.0.0.1 --server.port 8501
        fi
        exec "$python" -c 'from dotenv import load_dotenv; import os, sys; load_dotenv(".env", override=True); os.execv(sys.executable, [sys.executable, "-m", "streamlit", "run", "routing_demo_ui.py", "--server.address", "127.0.0.1", "--server.port", "8502"])'
        ;;
    status)
        require_setup
        systemctl is-active "${units[@]}" || true
        compose ps
        ;;
    stop)
        require_setup
        check_units
        for unit in "${units[@]}"; do
            if systemctl is-active --quiet "$unit"; then
                sudo systemctl stop "$unit"
            fi
        done
        compose stop "${services[@]}"
        ;;
    *)
        fail "Usage: bash scripts/demo_lab.sh {setup|start|dashboard|routing|status|stop}"
        ;;
esac
