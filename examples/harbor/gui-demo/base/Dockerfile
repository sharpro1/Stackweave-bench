# cuagui/desktop-base: the isolated desktop shared by the strong-GUI demo tasks.
# Three users: `gui` (X server, window manager, app window, GUI gateway), `desktop` (the agent) and `ref`
# (the support-ticket window: the stage's request as page images in /opt/cua-ref/tickets/<step>/, readable
# only by ref, so the agent learns it only from the screen and the app cannot read it either).
FROM debian:bookworm-slim

ENV DEBIAN_FRONTEND=noninteractive LANG=C.UTF-8 LC_ALL=C.UTF-8 LIBGL_ALWAYS_SOFTWARE=1

RUN apt-get -o Acquire::Retries=5 update && apt-get -o Acquire::Retries=5 install -y --no-install-recommends \
      ca-certificates curl wget git openssh-client sudo procps psmisc iproute2 less jq ripgrep unzip xz-utils file \
      build-essential pkg-config python3 python3-pip python3-venv python3-pil \
      xvfb xauth fluxbox xdotool x11-utils x11-xserver-utils ffmpeg dbus-x11 feh \
      libgl1-mesa-dri libglx-mesa0 libegl-mesa0 libegl1 libgles2 libgbm1 mesa-utils \
      fonts-dejavu fonts-noto-core fonts-noto-color-emoji fonts-noto-cjk fonts-liberation2 \
 && rm -rf /var/lib/apt/lists/*

# No wallpaper setter: without this stub fluxbox opens an error box.
RUN printf '#!/bin/sh\nexit 0\n' > /usr/local/bin/fbsetbg && chmod 755 /usr/local/bin/fbsetbg \
 && useradd -m -u 10001 -s /bin/bash desktop \
 && useradd -m -u 10002 -s /bin/bash gui \
 && useradd -m -u 10003 -s /usr/sbin/nologin ref \
 && chmod 700 /home/gui /home/ref \
 && install -d -o root -g ref -m 750 /opt/cua-ref /opt/cua-ref/tickets \
 && install -d -o desktop -g desktop /home/desktop/workspace /logs/agent/cua \
 && install -d -o gui -g gui -m 755 /home/gui/.fluxbox \
 && printf 'session.screen0.toolbar.visible: false\nsession.screen0.defaultDeco: NONE\nsession.screen0.workspaces: 1\n' \
      > /home/gui/.fluxbox/init \
 && printf '[app] (.*)\n  [Maximized] {yes}\n  [Deco] {NONE}\n[end]\n' > /home/gui/.fluxbox/apps \
 && printf 'background: none\n' > /home/gui/.fluxbox/overlay \
 && printf 'Mod1 Tab :NextWindow {static} (workspace=[current])\nMod1 Shift Tab :PrevWindow {static} (workspace=[current])\n' \
      > /home/gui/.fluxbox/keys \
 && chown -R gui:gui /home/gui/.fluxbox

# Claude Code for the agent user (the version Harbor's claude-code agent was run with before).
ARG CLAUDE_CODE_VERSION=2.1.326
RUN su desktop -c "curl -fsSL https://downloads.claude.ai/claude-code-releases/bootstrap.sh | bash -s -- ${CLAUDE_CODE_VERSION}" \
 && ln -sf /home/desktop/.local/bin/claude /usr/local/bin/claude \
 && su desktop -c 'claude --version'

COPY gui_server.py gui.py appctl.py cua_trajectory.py entrypoint.sh step-start.sh step-helper.sh ticket.sh /opt/cua/
# The ticket viewer only turns pages: no quitting, removing or saving pages from the keyboard (ticket.sh
# restarts it anyway).
RUN install -d -o ref -g ref /home/ref/.config /home/ref/.config/feh \
 && printf 'quit\nclose\nremove\ndelete\nsave_image\nsave_filelist\nreload_image\naction_0\n' > /home/ref/.config/feh/keys \
 && chown ref:ref /home/ref/.config/feh/keys
RUN chmod 755 /opt/cua/*.py /opt/cua/*.sh \
 && printf '#!/bin/sh\nexec /usr/bin/python3 /opt/cua/appctl.py "$@"\n' > /usr/local/bin/appctl \
 && printf '#!/bin/sh\nexec /usr/bin/python3 /opt/cua/gui.py "$@"\n' > /usr/local/bin/gui \
 && chmod 755 /usr/local/bin/appctl /usr/local/bin/gui

ENV DISPLAY=:101
WORKDIR /home/desktop/workspace
ENTRYPOINT ["/bin/sh", "/opt/cua/entrypoint.sh"]
