FROM debian:bookworm-slim
ENV DEBIAN_FRONTEND=noninteractive DISPLAY=:99
RUN apt-get -o Acquire::Retries=3 update && apt-get -o Acquire::Retries=3 install -y --no-install-recommends \
    xvfb fluxbox x11vnc novnc websockify xdotool xterm x11-utils python3 python3-pil \
    && rm -rf /var/lib/apt/lists/*
RUN useradd -m -u 10001 desktop
WORKDIR /app
COPY server.py entrypoint.sh /app/
USER desktop
EXPOSE 8000 6080
ENTRYPOINT ["/bin/sh", "/app/entrypoint.sh"]
