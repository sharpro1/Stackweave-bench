#!/bin/sh
# Run a command as the desktop user: cua-as-desktop COMMAND [ARG...]
#
# Kubernetes backends start the task container as root (runAsUser: 0, whatever the image USER says),
# run healthchecks and other hooks as root, and switch to the agent user with su. Docker runs all of
# them as the image user. Started as root, this switches to desktop before running the command (HOME,
# USER and LOGNAME follow; PATH and the rest of the image environment are kept), so the processes and
# files a command creates belong to the agent user in both cases. As any other user it runs the
# command unchanged.
#
# Tools are called by absolute path: as root, PATH can contain directories the agent user can write.
if [ "$(/usr/bin/id -u)" != 0 ]; then
    exec "$@"
fi
if /usr/bin/setpriv --reuid=desktop --regid=desktop --init-groups /bin/true 2>/dev/null; then
    exec /usr/bin/setpriv --reuid=desktop --regid=desktop --init-groups \
        /usr/bin/env HOME=/home/desktop USER=desktop LOGNAME=desktop "$@"
fi
echo "cua-as-desktop: cannot switch to desktop (CAP_SETUID/CAP_SETGID missing?); running as root" >&2
exec "$@"
