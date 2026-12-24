#!/bin/sh
set -eu
export XDG_RUNTIME_DIR=/tmp/desktop-runtime
mkdir -p "$XDG_RUNTIME_DIR"
chmod 700 "$XDG_RUNTIME_DIR"
Xvfb "$DISPLAY" -screen 0 1280x800x24 -nolisten tcp +extension GLX &
until xdpyinfo >/dev/null 2>&1; do sleep 0.2; done
x11vnc -display "$DISPLAY" -rfbport 5902 -localhost -forever -shared -nopw >/dev/null 2>&1 &
websockify --web=/usr/share/novnc "${CUA_BIND:-127.0.0.1}:6082" localhost:5902 >/dev/null 2>&1 &
dbus-run-session -- /bin/sh /app/coding-session.sh >/tmp/coding-session.log 2>&1 &
AGENT_PORT=8004 python3 /app/agent_server.py >/tmp/cua-agent.log 2>&1 &
exec python3 /app/server.py
