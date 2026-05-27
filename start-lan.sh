#!/usr/bin/env bash
# Start SecureChat bound to all interfaces (same Wi‑Fi / LAN).
# Usage:
#   ./start-lan.sh server    # terminal A — chat server
#   ./start-lan.sh web       # terminal B — browser UI
#   ./start-lan.sh both      # one terminal — server in background + web UI

set -euo pipefail

ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT"

if [[ -f "$ROOT/lan.env" ]]; then
  # shellcheck source=lan.env
  source "$ROOT/lan.env"
else
  export SECURECHAT_BIND_HOST=0.0.0.0
  export SECURECHAT_UDP_BIND=0.0.0.0
  export FLASK_BIND_HOST=0.0.0.0
fi

if [[ ! -d "$ROOT/venv" ]]; then
  echo "Missing venv. From project root run:"
  echo "  python3 -m venv venv && source venv/bin/activate && pip install -r requirements.txt"
  exit 1
fi

# shellcheck source=/dev/null
source "$ROOT/venv/bin/activate"

_lan_ip_hint() {
  local ip=""
  if command -v ipconfig >/dev/null 2>&1; then
    ip="$(ipconfig getifaddr en0 2>/dev/null || true)"
    [[ -z "$ip" ]] && ip="$(ipconfig getifaddr en1 2>/dev/null || true)"
  fi
  if [[ -z "$ip" ]] && command -v hostname >/dev/null 2>&1; then
    ip="$(hostname -I 2>/dev/null | awk '{print $1}' || true)"
  fi
  if [[ -n "$ip" ]]; then
    echo "From another device on your network, open: http://${ip}:5001"
  else
    echo "From another device, open: http://<this-computer-ip>:5001"
  fi
}

_cmd="${1:-}"

case "$_cmd" in
  server)
    echo "Starting chat server (TCP ${SECURECHAT_BIND_HOST:-0.0.0.0}:12345)…"
    cd "$ROOT/server"
    exec python3 server.py
    ;;
  web)
    echo "Starting web client (http://${FLASK_BIND_HOST:-0.0.0.0}:5001)…"
    _lan_ip_hint
    echo "On this Mac you can also use: http://127.0.0.1:5001"
    cd "$ROOT/client"
    exec python3 web_app.py
    ;;
  both)
    echo "Starting chat server in background…"
    cd "$ROOT/server"
    python3 server.py &
    SERVER_PID=$!
    trap 'kill "$SERVER_PID" 2>/dev/null || true' EXIT INT TERM
    sleep 1
    if ! kill -0 "$SERVER_PID" 2>/dev/null; then
      echo "Server failed to start. Run ./start-lan.sh server alone to see errors."
      exit 1
    fi
    echo "Server PID $SERVER_PID"
    echo "Starting web client…"
    _lan_ip_hint
    cd "$ROOT/client"
    exec python3 web_app.py
    ;;
  ""|help|-h|--help)
    echo "Usage: $0 {server|web|both}"
    echo ""
    echo "  server   Chat server only (run first, or use 'both')"
    echo "  web      Flask UI only (server must already be running unless using 'both')"
    echo "  both     Server in background + web UI in this terminal"
    echo ""
    echo "Environment: edit lan.env in the project root (loaded automatically)."
    exit 0
    ;;
  *)
    echo "Unknown command: $_cmd"
    echo "Run: $0 help"
    exit 1
    ;;
esac
