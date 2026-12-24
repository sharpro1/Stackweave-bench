#!/bin/sh
export DBUS_SYSTEM_BUS_ADDRESS="$DBUS_SESSION_BUS_ADDRESS"
gnome-shell --x11 --replace &
code --no-sandbox --disable-dev-shm-usage --disable-gpu /home/desktop/workspace/hello.py >/tmp/code.log 2>&1 &
wait
