#!/bin/sh
# step-helper.sh — root side of step-start.sh, started by entrypoint.sh.
#
# Harbor runs a step's healthcheck (step-start.sh) as the step's agent user (desktop), and after every
# step it chowns the mounted /logs/agent to the host user. Two things at a step start need root:
#   1. /logs/agent goes back to desktop, so Claude Code can write its session directory again and resume
#      (otherwise step 2 fails at once: "mkdir /logs/agent/sessions/...: Permission denied") and gui.py can
#      save its frames. The recorder's own folder (cua/trajectory) stays root's.
#   2. The desktop recorder starts the step's segment; it needs the X server, which desktop cannot reach.
# step-start.sh asks by creating $Q/request.<step>; this loop answers with $Q/done.<step>. A request
# made while the agent's Claude Code is running is refused, so the agent cannot restart the recording.
Q=/run/cua/stepq
LOG=/var/log/cua/step-helper.log
while :; do
    for req in "$Q"/request.*; do
        [ -f "$req" ] || continue
        step=${req#"$Q"/request.}
        rm -f "$req"
        case "$step" in
            "" | *[!A-Za-z0-9._-]*) echo "$(date -u +%FT%TZ) refused: bad step name" >>"$LOG"; continue ;;
        esac
        if pgrep -u desktop -x claude >/dev/null 2>&1; then
            echo "$(date -u +%FT%TZ) refused $step: the agent is running" >>"$LOG"
            continue
        fi
        if [ -d /logs/agent ]; then
            find /logs/agent -mindepth 1 -path /logs/agent/cua/trajectory -prune -o ! -user desktop \
                -exec chown -h desktop:desktop {} + 2>>"$LOG"
        fi
        DISPLAY=:101 XAUTHORITY=/home/gui/.Xauthority /usr/bin/python3 /opt/cua/cua_trajectory.py start \
            --step "$step" --prune-finalized >>"$LOG" 2>&1 || true
        # The recorder creates /logs/agent/cua as root: gui.py saves its screenshots in cua/frames.
        mkdir -p /logs/agent/cua/frames && chown desktop:desktop /logs/agent/cua/frames
        # This step's support ticket (if the task has one) replaces the previous one and comes to the front.
        pkill -u ref 2>/dev/null; sleep 0.3; pkill -9 -u ref 2>/dev/null
        if [ -d "/opt/cua-ref/tickets/$step" ]; then
            setpriv --reuid=ref --regid=ref --init-groups env HOME=/home/ref USER=ref LOGNAME=ref DISPLAY=:101 \
                LANG=C.UTF-8 /bin/sh /opt/cua/ticket.sh "$step" >/dev/null 2>&1 &
            i=0
            until DISPLAY=:101 XAUTHORITY=/home/gui/.Xauthority xdotool search --name "^Support ticket" >/dev/null 2>&1 \
                || [ "$i" -ge 40 ]; do sleep 0.25; i=$((i + 1)); done
            echo "$(date -u +%FT%TZ) ticket $step shown" >>"$LOG"
        fi
        echo "$(date -u +%FT%TZ) step $step started" >>"$LOG"
        : >"$Q/done.$step"
    done
    sleep 0.5
done
