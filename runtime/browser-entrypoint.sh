#!/bin/sh
set -eu
Xvfb :99 -screen 0 1280x800x24 -nolisten tcp &
until xdpyinfo >/dev/null 2>&1; do sleep 0.2; done
fluxbox >/dev/null 2>&1 &
x11vnc -display :99 -localhost -forever -shared -nopw >/dev/null 2>&1 &
websockify --web=/usr/share/novnc 127.0.0.1:6080 localhost:5900 >/dev/null 2>&1 &
chromium --no-sandbox --disable-dev-shm-usage --no-first-run --no-default-browser-check \
  --window-size=1100,700 --window-position=20,20 file:///app/demo.html >/dev/null 2>&1 &
exec python3 /app/server.py
