#!/bin/sh
# step-start.sh STEP  — Harbor step healthcheck. Harbor runs it as the step's agent user (desktop).
# 1. A Claude Code process that outlived the previous step (Harbor's agent timeout does not end it) is
#    stopped, so it cannot keep working in this step.
# 2. The root helper (step-helper.sh) gives /logs/agent back to desktop and starts the desktop
#    recorder's segment for this step; this script waits for it (at most 60 s).
# Always exits 0: recording problems never fail a step.
STEP="$1"
Q=/run/cua/stepq
pkill -u desktop -x claude 2>/dev/null || true
sleep 1
pkill -9 -u desktop -x claude 2>/dev/null || true
rm -f "$Q/done.$STEP" 2>/dev/null
if : >"$Q/request.$STEP" 2>/dev/null; then
    i=0
    until [ -f "$Q/done.$STEP" ] || [ "$i" -ge 120 ]; do sleep 0.5; i=$((i + 1)); done
fi
exit 0
