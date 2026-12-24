#!/usr/bin/env python3
"""Desktop control for the agent: screenshots, mouse and keyboard on the 1280x800 screen.

  python3 /opt/cua/gui.py screenshot                 save a PNG and print its path (open it to look)
  python3 /opt/cua/gui.py click X Y [--right|--middle] [--double]
  python3 /opt/cua/gui.py move X Y
  python3 /opt/cua/gui.py drag X1 Y1 X2 Y2 [--right] [--steps N] [--hold-ms MS]
  python3 /opt/cua/gui.py down X Y [--right]         press a mouse button (and up X Y to release it)
  python3 /opt/cua/gui.py up X Y [--right]
  python3 /opt/cua/gui.py scroll AMOUNT [--at X Y] [--horizontal]   positive = up (or left)
  python3 /opt/cua/gui.py write 'TEXT'               type printable ASCII text
  python3 /opt/cua/gui.py press KEY [KEY ...]        one key or a combination, e.g. press ctrl r
  python3 /opt/cua/gui.py hold KEY [KEY ...] --ms N  hold keys down for N ms
  python3 /opt/cua/gui.py keydown KEY / keyup KEY
  python3 /opt/cua/gui.py cursor                     print the pointer position
  python3 /opt/cua/gui.py windows                    list the open windows (the front one is marked)
  python3 /opt/cua/gui.py focus 'TITLE'              bring the window whose title contains TITLE (or whose app
                                                     name is TITLE) to the front; waits up to 10 s for it
                                                     (alt+tab cycles through the windows as well)

Coordinates are screenshot pixels (origin top left). Keys: letters, digits, f1-f12, enter, escape, tab,
space, backspace, delete, up/down/left/right, home, end, pageup, pagedown, ctrl, alt, shift.
"""

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

BASE = "http://127.0.0.1:8010"
FRAMES = Path("/logs/agent/cua/frames")


def call(path, data=None, timeout=60):
    body = None if data is None else json.dumps(data).encode()
    req = Request(BASE + path, data=body)
    if body is not None:
        req.add_header("Content-Type", "application/json")
    try:
        with urlopen(req, timeout=timeout) as resp:
            return resp.read()
    except HTTPError as exc:
        detail = exc.read().decode(errors="replace")
        sys.exit(f"error: {detail}")
    except URLError as exc:
        sys.exit(f"error: the desktop is not reachable ({exc.reason})")


def button(opts):
    return "right" if opts.right else "middle" if getattr(opts, "middle", False) else "left"


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("screenshot")
    sub.add_parser("cursor")
    c = sub.add_parser("click"); c.add_argument("x", type=int); c.add_argument("y", type=int)
    c.add_argument("--right", action="store_true"); c.add_argument("--middle", action="store_true")
    c.add_argument("--double", action="store_true")
    m = sub.add_parser("move"); m.add_argument("x", type=int); m.add_argument("y", type=int)
    d = sub.add_parser("drag")
    for name in ("x1", "y1", "x2", "y2"):
        d.add_argument(name, type=int)
    d.add_argument("--right", action="store_true"); d.add_argument("--steps", type=int, default=12)
    d.add_argument("--hold-ms", type=int, default=80)
    for name in ("down", "up"):
        b = sub.add_parser(name); b.add_argument("x", type=int); b.add_argument("y", type=int)
        b.add_argument("--right", action="store_true")
    s = sub.add_parser("scroll"); s.add_argument("amount", type=int)
    s.add_argument("--at", nargs=2, type=int, metavar=("X", "Y")); s.add_argument("--horizontal", action="store_true")
    w = sub.add_parser("write"); w.add_argument("text")
    k = sub.add_parser("press"); k.add_argument("keys", nargs="+")
    h = sub.add_parser("hold"); h.add_argument("keys", nargs="+"); h.add_argument("--ms", type=int, required=True)
    for name in ("keydown", "keyup"):
        sub.add_parser(name).add_argument("keys", nargs="+")
    sub.add_parser("windows")
    sub.add_parser("focus").add_argument("title")
    o = p.parse_args()

    result = "ok"
    if o.cmd == "screenshot":
        FRAMES.mkdir(parents=True, exist_ok=True)
        path = FRAMES / f"{datetime.now(timezone.utc):%Y%m%dT%H%M%S%fZ}.png"
        path.write_bytes(call("/v1/screenshot"))
        result = str(path)
    elif o.cmd == "cursor":
        result = call("/v1/cursor").decode()
    elif o.cmd == "click":
        call("/v1/mouse/click", {"x": o.x, "y": o.y, "button": button(o), "count": 2 if o.double else 1})
    elif o.cmd == "move":
        call("/v1/mouse/move", {"x": o.x, "y": o.y})
    elif o.cmd == "drag":
        call("/v1/mouse/drag", {"x1": o.x1, "y1": o.y1, "x2": o.x2, "y2": o.y2, "button": button(o),
                                "steps": o.steps, "hold_ms": o.hold_ms})
    elif o.cmd in ("down", "up"):
        call(f"/v1/mouse/{o.cmd}", {"x": o.x, "y": o.y, "button": button(o)})
    elif o.cmd == "scroll":
        data = {"amount": o.amount, "horizontal": o.horizontal}
        if o.at:
            data.update(x=o.at[0], y=o.at[1])
        call("/v1/mouse/scroll", data)
    elif o.cmd == "write":
        call("/v1/keyboard/write", {"text": o.text})
    elif o.cmd == "press":
        call("/v1/keyboard/press", {"keys": o.keys})
    elif o.cmd == "hold":
        call("/v1/keyboard/hold", {"keys": o.keys, "duration_ms": o.ms})
    elif o.cmd in ("keydown", "keyup"):
        call(f"/v1/keyboard/{o.cmd[3:]}", {"keys": o.keys})
    elif o.cmd == "windows":
        result = "\n".join(("* " if w["front"] else "  ") + w["title"] + (f"   [app: {w['app']}]" if w.get("app") else "")
                           for w in json.loads(call("/v1/windows")))
    elif o.cmd == "focus":
        call("/v1/window/focus", {"title": o.title})
    print(result)


if __name__ == "__main__":
    main()
