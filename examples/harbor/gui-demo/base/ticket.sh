#!/bin/sh
# ticket.sh STEP — the support-ticket window of a step, run as `ref` by step-helper.sh.
# Shows /opt/cua-ref/tickets/STEP/*.png (pre-rendered pages: the customer's message and its annotated
# screenshots) in one window titled "Support ticket", one page at a time (Left/Right arrow keys).
# Restarted if it closes. Only ref can read the pages; the agent sees them only through the screen.
DIR=/opt/cua-ref/tickets/$1
[ -d "$DIR" ] || exit 0
while :; do
    feh --title "Support ticket - page %u of %l" --scale-down --image-bg black --no-menus \
        --geometry 1280x800+0+0 "$DIR"/*.png >/dev/null 2>&1
    sleep 1
done
