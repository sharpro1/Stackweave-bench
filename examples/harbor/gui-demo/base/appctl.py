#!/usr/bin/env python3
"""appctl: start, stop and restart the app (sh run.sh in the workspace) without a background job.

  appctl restart        stop the app, start `sh run.sh` again, wait until it answers, print the result
  appctl start | stop | status
  appctl logs [N]       last N lines of the app log (default 80)

The app runs under a small supervisor that the desktop session starts, so restarting it never leaves a
process attached to your shell. The supervisor itself: appctl.py --serve (started by the entrypoint).
"""

import json
import os
import signal
import socket
import subprocess
import sys
import threading
import time
import urllib.request
from pathlib import Path

SOCK = os.environ.get("APPCTL_SOCK", "/run/cua/appctl/appctl.sock")
WORKDIR = Path(os.environ.get("APP_WORKDIR", "/home/desktop/workspace"))
LOG = Path(os.environ.get("APP_LOG", "/tmp/app.log"))
HEALTH = os.environ.get("APP_HEALTH_URL", "")
TIMEOUT = int(os.environ.get("APP_START_TIMEOUT", "300"))


class Supervisor:
    def __init__(self):
        self.proc = None
        self.lock = threading.Lock()
        self.started_at = None

    def running(self):
        return self.proc is not None and self.proc.poll() is None

    def stop(self):
        if not self.running():
            self.proc = None
            return "stopped"
        pgid = os.getpgid(self.proc.pid)
        os.killpg(pgid, signal.SIGTERM)
        for _ in range(100):
            if self.proc.poll() is not None:
                break
            time.sleep(0.1)
        else:
            os.killpg(pgid, signal.SIGKILL)
            self.proc.wait(5)
        self.proc = None
        return "stopped"

    def healthy(self):
        if not HEALTH:
            return True
        try:
            with urllib.request.urlopen(HEALTH, timeout=3) as r:
                return r.status < 500
        except Exception:  # noqa: BLE001
            return False

    def start(self):
        if self.running():
            return {"ok": True, "message": "already running"}
        with open(LOG, "ab") as log:
            log.write(f"\n===== appctl start {time.strftime('%H:%M:%S')} =====\n".encode())
            self.proc = subprocess.Popen(["sh", "run.sh"], cwd=WORKDIR, stdout=log, stderr=log,
                                         stdin=subprocess.DEVNULL, start_new_session=True)
        self.started_at = time.time()
        deadline = time.time() + TIMEOUT
        while time.time() < deadline:
            if self.proc.poll() is not None:
                return {"ok": False, "message": f"run.sh exited with code {self.proc.returncode}",
                        "log": tail(60)}
            if self.healthy():
                return {"ok": True, "message": f"running (pid {self.proc.pid}), answered after "
                                               f"{time.time() - self.started_at:.0f}s"}
            time.sleep(1)
        return {"ok": False, "message": f"not answering {HEALTH} after {TIMEOUT}s", "log": tail(60)}

    def handle(self, cmd):
        with self.lock:
            if cmd == "start":
                return self.start()
            if cmd == "stop":
                return {"ok": True, "message": self.stop()}
            if cmd == "restart":
                self.stop()
                return self.start()
            if cmd == "status":
                if not self.running():
                    return {"ok": True, "message": "stopped"}
                return {"ok": True, "message": f"running (pid {self.proc.pid}, up "
                                               f"{time.time() - self.started_at:.0f}s, "
                                               f"{'answering' if self.healthy() else 'not answering'})"}
        return {"ok": False, "message": f"unknown command {cmd!r}"}


def tail(n):
    try:
        return "\n".join(LOG.read_text(errors="replace").splitlines()[-n:])
    except OSError:
        return ""


def serve():
    sup = Supervisor()
    path = Path(SOCK)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        path.unlink()
    srv = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    srv.bind(SOCK)
    os.chmod(SOCK, 0o600)
    srv.listen(4)
    print(json.dumps(sup.handle("start")), flush=True)
    while True:
        conn, _ = srv.accept()
        with conn:
            cmd = conn.recv(256).decode().strip()
            conn.sendall(json.dumps(sup.handle(cmd)).encode())


def main():
    if sys.argv[1:2] == ["--serve"]:
        return serve()
    cmd = sys.argv[1] if len(sys.argv) > 1 else "status"
    if cmd in ("-h", "--help"):
        print(__doc__)
        return
    if cmd == "logs":
        print(tail(int(sys.argv[2]) if len(sys.argv) > 2 else 80))
        return
    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    try:
        s.connect(SOCK)
    except OSError:
        sys.exit("appctl: the app supervisor is not running")
    s.settimeout(TIMEOUT + 60)
    s.sendall(cmd.encode())
    chunks = []
    while True:
        chunk = s.recv(65536)
        if not chunk:
            break
        chunks.append(chunk)
    reply = json.loads(b"".join(chunks).decode())
    print(reply["message"])
    if reply.get("log"):
        print("--- last lines of the app log ---\n" + reply["log"])
    sys.exit(0 if reply.get("ok") else 1)


if __name__ == "__main__":
    main()
