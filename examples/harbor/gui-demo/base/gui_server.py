#!/usr/bin/env python3
"""GUI gateway for the isolated desktop: the only way the agent reaches the screen.

Runs as the `gui` user, which owns the X server and its auth cookie. The agent user (`desktop`) has no
X access of its own; it sends screenshot and input requests here (python3 /opt/cua/gui.py). Every request
is appended to /var/log/cua/gui-actions.jsonl, which only `gui` can write, so the verifier gets a record of
the agent's desktop use that the agent cannot edit.

Endpoints (JSON bodies, 127.0.0.1 only):
  GET  /v1/info, /v1/screenshot (PNG), /v1/cursor, /v1/windows (titles, which one is in front)
  POST /v1/window/focus {title}   bring the first window whose title contains `title` to the front
  POST /v1/mouse/move {x,y}
       /v1/mouse/click {x?,y?,button?,count?}
       /v1/mouse/down, /v1/mouse/up {x?,y?,button?}
       /v1/mouse/drag {x1,y1,x2,y2,button?,steps?,hold_ms?}
       /v1/mouse/scroll {amount, x?, y?, horizontal?}
       /v1/keyboard/write {text}
       /v1/keyboard/press {keys}
       /v1/keyboard/hold {keys, duration_ms}
       /v1/keyboard/down, /v1/keyboard/up {keys}
"""

import io
import json
import os
import re
import subprocess
import threading
import time
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from PIL import ImageGrab

WIDTH, HEIGHT = int(os.environ.get("CUA_WIDTH", "1280")), int(os.environ.get("CUA_HEIGHT", "800"))
BIND, PORT = "127.0.0.1", int(os.environ.get("CUA_GUI_PORT", "8010"))
DISPLAY = os.environ.get("DISPLAY", ":101")
LOG = os.environ.get("CUA_GUI_LOG", "/var/log/cua/gui-actions.jsonl")
BUTTONS = {"left": "1", "middle": "2", "right": "3"}
KEYS = {"enter": "Return", "return": "Return", "tab": "Tab", "backspace": "BackSpace", "escape": "Escape",
        "esc": "Escape", "space": "space", "delete": "Delete", "insert": "Insert", "up": "Up", "down": "Down",
        "left": "Left", "right": "Right", "home": "Home", "end": "End", "pageup": "Page_Up",
        "pagedown": "Page_Down", "ctrl": "ctrl", "control": "ctrl", "alt": "alt", "shift": "shift",
        "super": "super", "meta": "super", "minus": "minus", "plus": "plus", "equal": "equal",
        "comma": "comma", "period": "period", "slash": "slash", "backslash": "backslash",
        "bracketleft": "bracketleft", "bracketright": "bracketright", "semicolon": "semicolon",
        "apostrophe": "apostrophe", "grave": "grave"}
LOCK = threading.Lock()


def log(entry):
    entry = {"time": datetime.now(timezone.utc).isoformat(), **entry}
    with LOCK, open(LOG, "a") as f:
        f.write(json.dumps(entry) + "\n")


def coordinate(value, limit):
    if type(value) is not int or not 0 <= value < limit:
        raise ValueError(f"coordinate {value!r} is outside the {WIDTH}x{HEIGHT} screen")
    return str(value)


def keysym(value):
    if not isinstance(value, str) or not value:
        raise ValueError("invalid key")
    key = value.lower()
    if key in KEYS:
        return KEYS[key]
    if re.fullmatch(r"[a-z0-9]", key):
        return key
    if re.fullmatch(r"f(?:[1-9]|1[0-2])", key):
        return key.upper()
    raise ValueError(f"unsupported key {value!r}")


def keys_of(data):
    value = data["keys"]
    parts = [value] if isinstance(value, str) else value
    if not isinstance(parts, list) or not 1 <= len(parts) <= 4:
        raise ValueError("keys must contain one to four keys")
    return [keysym(k) for k in parts]


def xdotool(*args):
    subprocess.run(["xdotool", *args], check=True, timeout=30, capture_output=True,
                   env=dict(os.environ, DISPLAY=DISPLAY))


def button_of(data):
    name = data.get("button", "left")
    if name not in BUTTONS:
        raise ValueError("button must be left, middle or right")
    return BUTTONS[name]


def maybe_move(data):
    if ("x" in data) != ("y" in data):
        raise ValueError("x and y must be given together")
    if "x" in data:
        xdotool("mousemove", coordinate(data["x"], WIDTH), coordinate(data["y"], HEIGHT))


def cursor():
    out = subprocess.run(["xdotool", "getmouselocation", "--shell"], check=True, capture_output=True, text=True,
                         timeout=10, env=dict(os.environ, DISPLAY=DISPLAY)).stdout
    values = dict(line.split("=", 1) for line in out.split() if "=" in line)
    return {"x": int(values.get("X", 0)), "y": int(values.get("Y", 0))}


def act(path, data):
    if path == "/v1/mouse/move":
        xdotool("mousemove", coordinate(data["x"], WIDTH), coordinate(data["y"], HEIGHT))
    elif path == "/v1/mouse/click":
        count = data.get("count", 1)
        if type(count) is not int or count not in (1, 2, 3):
            raise ValueError("count must be 1, 2 or 3")
        maybe_move(data)
        xdotool("click", "--repeat", str(count), "--delay", "90", button_of(data))
    elif path in ("/v1/mouse/down", "/v1/mouse/up"):
        maybe_move(data)
        xdotool("mousedown" if path.endswith("down") else "mouseup", button_of(data))
    elif path == "/v1/mouse/drag":
        x1, y1 = int(coordinate(data["x1"], WIDTH)), int(coordinate(data["y1"], HEIGHT))
        x2, y2 = int(coordinate(data["x2"], WIDTH)), int(coordinate(data["y2"], HEIGHT))
        steps = data.get("steps", 12)
        hold = data.get("hold_ms", 80)
        if type(steps) is not int or not 1 <= steps <= 100 or type(hold) is not int or not 0 <= hold <= 3000:
            raise ValueError("steps must be 1-100 and hold_ms 0-3000")
        button = button_of(data)
        xdotool("mousemove", str(x1), str(y1))
        xdotool("mousedown", button)
        time.sleep(hold / 1000)
        for i in range(1, steps + 1):
            xdotool("mousemove", str(round(x1 + (x2 - x1) * i / steps)), str(round(y1 + (y2 - y1) * i / steps)))
            time.sleep(0.015)
        time.sleep(hold / 1000)
        xdotool("mouseup", button)
    elif path == "/v1/mouse/scroll":
        amount = data["amount"]
        if type(amount) is not int or amount == 0 or abs(amount) > 50:
            raise ValueError("amount must be a nonzero integer between -50 and 50")
        maybe_move(data)
        if data.get("horizontal"):
            wheel = "6" if amount > 0 else "7"
        else:
            wheel = "4" if amount > 0 else "5"
        xdotool("click", "--repeat", str(abs(amount)), "--delay", "40", wheel)
    elif path == "/v1/keyboard/write":
        text = data["text"]
        if not isinstance(text, str) or not 0 < len(text) <= 2000 or not all(32 <= ord(c) <= 126 or c == "\n" for c in text):
            raise ValueError("text must be 1-2000 printable ASCII characters")
        xdotool("type", "--clearmodifiers", "--delay", "12", "--", text)
    elif path == "/v1/keyboard/press":
        xdotool("key", "--clearmodifiers", "+".join(keys_of(data)))
    elif path == "/v1/keyboard/hold":
        names, duration = keys_of(data), data["duration_ms"]
        if type(duration) is not int or not 1 <= duration <= 10000:
            raise ValueError("duration_ms must be 1-10000")
        xdotool("keydown", *names, "sleep", f"{duration / 1000:.3f}", "keyup", *reversed(names))
    elif path in ("/v1/keyboard/down", "/v1/keyboard/up"):
        xdotool("keydown" if path.endswith("down") else "keyup", *keys_of(data))
    elif path == "/v1/window/focus":
        title = data["title"]
        if not isinstance(title, str) or not 0 < len(title) <= 100:
            raise ValueError("title must be 1-100 characters")
        # A page that reloads (after `appctl restart`) shows its address as the title for a few seconds:
        # wait up to 10 s for a window whose title or application name matches.
        deadline, match = time.monotonic() + 10, []
        while True:
            match = [w for w in windows() if title.lower() in w["title"].lower() or title.lower() == w["app"].lower()]
            if match or time.monotonic() > deadline:
                break
            time.sleep(0.5)
        if not match:
            raise ValueError(f"no window whose title contains {title!r} (see `gui.py windows`)")
        xdotool("windowactivate", "--sync", str(match[0]["id"]))
    else:
        return False
    return True


def windows():
    """The managed top-level windows that have a title, in the window manager's client order. `front` marks
    the active window (_NET_ACTIVE_WINDOW): fluxbox does not update _NET_CLIENT_LIST_STACKING when a window
    is activated, so the stacking list cannot say which window is in front."""
    env = dict(os.environ, DISPLAY=DISPLAY)

    def root_ids(prop):
        out = subprocess.run(["xprop", "-root", prop], capture_output=True, text=True, timeout=10, env=env).stdout
        return [int(x, 16) for x in re.findall(r"0x[0-9a-f]+", out)]

    visible = set(map(int, subprocess.run(["xdotool", "search", "--onlyvisible", "--name", "."], capture_output=True,
                                          text=True, timeout=10, env=env).stdout.split()))
    active = root_ids("_NET_ACTIVE_WINDOW")
    found = []
    for wid in root_ids("_NET_CLIENT_LIST"):
        if wid not in visible:
            continue
        name = subprocess.run(["xdotool", "getwindowname", str(wid)], capture_output=True, text=True, timeout=10,
                              env=env).stdout.strip()
        if name:
            cls = subprocess.run(["xprop", "-id", str(wid), "WM_CLASS"], capture_output=True, text=True, timeout=10,
                                 env=env).stdout
            parts = re.findall(r'"([^"]*)"', cls)
            found.append({"id": wid, "title": name, "app": parts[-1] if parts else "",
                          "front": bool(active) and wid == active[0]})
    return found


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def reply(self, status, body, content_type):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def json_reply(self, status, value):
        self.reply(status, json.dumps(value).encode(), "application/json")

    def do_GET(self):
        if self.path == "/v1/info":
            return self.json_reply(200, {"width": WIDTH, "height": HEIGHT, "format": "png"})
        if self.path == "/v1/cursor":
            return self.json_reply(200, cursor())
        if self.path == "/v1/windows":
            found = windows()
            log({"action": "windows"})
            return self.json_reply(200, [{"title": w["title"], "app": w["app"], "front": w["front"]} for w in found])
        if self.path == "/v1/screenshot":
            try:
                buf = io.BytesIO()
                ImageGrab.grab(xdisplay=DISPLAY).save(buf, format="PNG")
                log({"action": "screenshot"})
                return self.reply(200, buf.getvalue(), "image/png")
            except Exception as exc:  # noqa: BLE001
                return self.json_reply(500, {"error": f"screenshot failed: {exc}"})
        self.json_reply(404, {"error": "unknown endpoint"})

    def do_POST(self):
        data = {}
        try:
            if self.headers.get_content_type() != "application/json":
                raise ValueError("Content-Type must be application/json")
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= 16384:
                raise ValueError("invalid request size")
            data = json.loads(self.rfile.read(length))
            if not isinstance(data, dict):
                raise ValueError("request body must be an object")
            if not act(self.path, data):
                return self.json_reply(404, {"error": "unknown endpoint"})
            log({"action": self.path.removeprefix("/v1/"), "args": data, "ok": True})
            self.json_reply(200, {"ok": True})
        except (ValueError, TypeError, KeyError, json.JSONDecodeError) as exc:
            log({"action": self.path.removeprefix("/v1/"), "args": data, "ok": False, "error": str(exc)})
            self.json_reply(400, {"error": str(exc)})
        except subprocess.SubprocessError:
            self.json_reply(500, {"error": "desktop action failed"})


if __name__ == "__main__":
    ThreadingHTTPServer((BIND, PORT), Handler).serve_forever()
