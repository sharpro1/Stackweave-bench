#!/bin/sh
# Isolated desktop entrypoint (runs as root, drops privileges per process).
#   gui      owns the X server and its auth cookie, runs the window manager, the app window (browser or
#            desktop app) and the GUI gateway /opt/cua/gui_server.py (127.0.0.1:8010, logged).
#   desktop  is the agent: it edits the workspace, runs `appctl` and reaches the screen only through
#            python3 /opt/cua/gui.py. It cannot connect to the X server, read gui's home or run the
#            browser/app binaries itself.
set -eu
export DISPLAY=:101 XAUTHORITY=/home/gui/.Xauthority
[ -f /opt/cua/task.env ] && . /opt/cua/task.env

as_gui() { setpriv --reuid=gui --regid=gui --init-groups env HOME=/home/gui USER=gui LOGNAME=gui \
    DISPLAY="$DISPLAY" XAUTHORITY="$XAUTHORITY" XDG_RUNTIME_DIR=/run/cua/gui-runtime LANG=C.UTF-8 "$@"; }
as_desktop() { setpriv --reuid=desktop --regid=desktop --init-groups env HOME=/home/desktop USER=desktop \
    LOGNAME=desktop PATH="$PATH" LANG=C.UTF-8 APP_HEALTH_URL="${APP_HEALTH_URL:-}" \
    APP_START_TIMEOUT="${APP_START_TIMEOUT:-300}" "$@"; }

mkdir -p /run/cua/appctl /run/cua/gui-runtime /var/log/cua /var/lib/cua
chown desktop:desktop /run/cua/appctl && chmod 700 /run/cua/appctl
chown gui:gui /run/cua/gui-runtime /var/log/cua /var/lib/cua && chmod 700 /run/cua/gui-runtime
chmod 755 /var/log/cua
for f in gui-actions.jsonl gui-server.log session.log; do
    touch "/var/log/cua/$f"; chown gui:gui "/var/log/cua/$f"; chmod 644 "/var/log/cua/$f"
done

if [ ! -s "$XAUTHORITY" ]; then
    cookie=$(od -An -N16 -tx1 /dev/urandom | tr -d ' \n')
    as_gui xauth -q -f "$XAUTHORITY" add "$DISPLAY" . "$cookie"
fi
chown gui:gui "$XAUTHORITY" && chmod 600 "$XAUTHORITY"

as_gui Xvfb "$DISPLAY" -auth "$XAUTHORITY" -screen 0 1280x800x24 -nolisten tcp -noreset +extension GLX \
    >/var/log/cua/xvfb.log 2>&1 &
i=0
until as_gui xdpyinfo >/dev/null 2>&1; do
    i=$((i + 1)); [ "$i" -gt 150 ] && { echo "X server did not start" >&2; break; }; sleep 0.2
done
# Some clients (Chromium's GPU process, WebKit's web process) connect without reading the cookie file:
# admit gui and root by local uid as well. The agent user stays shut out.
as_gui xhost +SI:localuser:gui >/dev/null 2>&1 || true
as_gui xhost +SI:localuser:root >/dev/null 2>&1 || true
as_gui xhost +SI:localuser:ref >/dev/null 2>&1 || true
as_gui fluxbox >/var/log/cua/wm.log 2>&1 &
as_gui /usr/bin/python3 /opt/cua/gui_server.py >>/var/log/cua/gui-server.log 2>&1 &

# Root side of the step healthcheck (see step-helper.sh): desktop drops requests into /run/cua/stepq.
mkdir -p /run/cua/stepq && chown desktop:desktop /run/cua/stepq && chmod 700 /run/cua/stepq
touch /var/log/cua/step-helper.log && chmod 644 /var/log/cua/step-helper.log
/bin/sh /opt/cua/step-helper.sh >/dev/null 2>&1 &

# The app (sh run.sh in the workspace) under its supervisor, as the agent user.
if [ -f /home/desktop/workspace/run.sh ] && [ "${CUA_APPCTL:-1}" = 1 ]; then
    as_desktop /usr/bin/python3 /opt/cua/appctl.py --serve >/var/log/cua/appctl.log 2>&1 &
fi
# The app window (task-specific), as gui.
if [ -f /opt/cua/session.sh ] && [ "${CUA_SESSION:-1}" = 1 ]; then
    as_gui sh /opt/cua/session.sh >>/var/log/cua/session.log 2>&1 &
fi

if [ "$#" -gt 0 ]; then exec "$@"; fi
exec sleep infinity
