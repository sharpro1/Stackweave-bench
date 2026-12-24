#!/bin/sh
export DBUS_SYSTEM_BUS_ADDRESS="$DBUS_SESSION_BUS_ADDRESS"
gnome-shell --x11 --replace &
chromium --no-sandbox --disable-dev-shm-usage --no-first-run --no-default-browser-check \
  --window-size=1100,700 file:///app/demo.html >/dev/null 2>&1 &
wait
