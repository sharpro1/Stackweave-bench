#!/bin/sh
set -eu
Xvfb :99 -screen 0 1280x800x24 -nolisten tcp &
until xdpyinfo >/dev/null 2>&1; do sleep 0.2; done
fluxbox >/dev/null 2>&1 &
xterm -geometry 90x30+80+80 -title 'CUA validation terminal' &
x11vnc -display :99 -localhost -forever -shared -nopw >/dev/null 2>&1 &
websockify --web=/usr/share/novnc 127.0.0.1:6080 localhost:5900 >/dev/null 2>&1 &
exec python3 /app/server.py
