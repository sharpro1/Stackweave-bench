#!/usr/bin/env python3
"""Per-step agent trajectory recorder for the CUA X11 desktop (Harbor tasks).

One segment per Harbor step, recorded from outside the agent, so the record does not
depend on which tool the agent used:

  video.mp4           desktop video (ffmpeg x11grab, H.264). Written as fragmented MP4
                      while recording (playable even if the container is killed) and
                      remuxed to a standard faststart MP4 on a clean stop.
  input-events.jsonl  every key, button and pointer-motion event the X server processes,
                      from any source (xdotool, the agent HTTP API, /opt/cua/gui.py, noVNC),
                      captured with the RECORD extension. Motion is thinned to <= 5 lines/s.
  windows.jsonl       focus changes, title changes, windows opened and closed (EWMH via xprop).
  segment.json        settings, process status, video facts and summary counts.

Commands:
  start --step NAME [--prune-finalized]   begin a segment in ROOT/NAME (idempotent per step)
  stop                                    finish the active segment and write segment.json
  status                                  print the active segment
  summarize DIR                           recompute the summary of a segment directory
  selftest                                record a scripted session on a private display
Every command except a usage error exits 0, so recording problems never fail a benchmark
step. Harbor wiring and limits: docs/TRAJECTORY-RECORDING.md.
"""

import argparse
import bisect
import ctypes
import hashlib
import json
import os
import re
import shutil
import signal
import struct
import subprocess
import sys
import tempfile
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

SCHEMA = "cua-trajectory-segment-v1"
RUNTIME = Path(os.environ.get("CUA_TRAJECTORY_RUNTIME", "/tmp/cua-trajectory"))
DEFAULT_ROOT = os.environ.get("CUA_TRAJECTORY_ROOT", "/logs/agent/cua/trajectory")
STEP_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,99}$")
EVENT_NAMES = {2: "key_press", 3: "key_release", 4: "button_press", 5: "button_release", 6: "motion"}
MODIFIER_KEYS = re.compile(r"^(Shift|Control|Alt|Meta|Super|Hyper|ISO_Level\d_Shift|Caps_Lock|Num_Lock)")
NON_TEXT_KEYS = {
    "Return", "KP_Enter", "BackSpace", "Tab", "ISO_Left_Tab", "Escape", "Delete", "Insert",
    "Home", "End", "Page_Up", "Page_Down", "Prior", "Next", "Up", "Down", "Left", "Right",
    "Print", "Menu", "Pause", "Scroll_Lock",
}
SHORTCUT_MASK = 4 | 8 | 64  # ControlMask | Mod1Mask (Alt) | Mod4Mask (Super)
SCROLL_BUTTONS = {4: "up", 5: "down", 6: "left", 7: "right"}


def utc(timestamp):
    return datetime.fromtimestamp(timestamp, timezone.utc).isoformat()


def write_json(path, value):
    temporary = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n")
    os.replace(temporary, path)


def read_json(path, default=None):
    try:
        return json.loads(Path(path).read_text())
    except (OSError, ValueError):
        return default


def read_jsonl(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as stream:
            for line in stream:
                try:
                    yield json.loads(line)
                except ValueError:
                    continue  # a line cut by a kill
    except OSError:
        return


def report(value):
    print(json.dumps(value, ensure_ascii=False))
    return 0


# ---------------------------------------------------------------- processes

def start_ticks(pid):
    """Process start time; with the pid it identifies a process across pid reuse."""
    try:
        fields = (Path("/proc") / str(pid) / "stat").read_text().rsplit(")", 1)[1].split()
        return None if fields[0] in ("Z", "X") else fields[19]
    except (OSError, IndexError):
        return None


def alive(process):
    return bool(process) and process.get("start") is not None and start_ticks(process["pid"]) == process["start"]


def spawn(command, log_path, env=None):
    # Own session, no inherited stdout: the `docker exec` that runs `start` must not wait
    # for these children, and they must survive it.
    with open(log_path, "ab") as log:
        child = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=log, stderr=log,
                                 start_new_session=True, close_fds=True, env=env)
    return {"pid": child.pid, "start": start_ticks(child.pid), "command": command[:4]}


# ---------------------------------------------------------------- display helpers

def display_size(display):
    try:
        output = subprocess.run(["xdpyinfo", "-display", display], capture_output=True, text=True, timeout=10).stdout
        match = re.search(r"dimensions:\s+(\d+)x(\d+) pixels", output)
        if match:
            return int(match.group(1)) // 2 * 2, int(match.group(2)) // 2 * 2
    except (OSError, subprocess.SubprocessError):
        pass
    return 1280, 800


QUOTED = re.compile(r'"((?:[^"\\]|\\.)*)"')


def xprop(arguments, timeout=2):
    try:
        result = subprocess.run(["xprop", *arguments], capture_output=True, text=True, timeout=timeout,
                                env=dict(os.environ, LANG="C.UTF-8", LC_ALL="C.UTF-8"))
        return result.stdout if result.returncode == 0 else ""
    except (OSError, subprocess.SubprocessError):
        return ""


def unquote(value):
    return re.sub(r"\\(.)", r"\1", value)


def window_info(window):
    output = xprop(["-id", window, "-notype", "WM_CLASS", "_NET_WM_NAME", "WM_NAME", "_NET_WM_PID"])
    info = {"window": window, "wm_class": None, "title": None, "pid": None}
    for line in output.splitlines():
        name, _, value = line.partition("=")
        name = name.strip()
        if name == "WM_CLASS":
            info["wm_class"] = [unquote(item) for item in QUOTED.findall(value)]
        elif name in ("_NET_WM_NAME", "WM_NAME") and info["title"] is None:
            found = QUOTED.findall(value)
            if found:
                info["title"] = unquote(found[0])[:300]
        elif name == "_NET_WM_PID":
            try:
                info["pid"] = int(value.strip())
            except ValueError:
                pass
    classes = info["wm_class"] or []
    info["app"] = (classes[-1] if classes else "unknown").lower()
    return info


def root_windows():
    output = xprop(["-root", "-notype", "_NET_ACTIVE_WINDOW", "_NET_CLIENT_LIST"])
    active, clients = None, []
    for line in output.splitlines():
        if line.startswith("_NET_ACTIVE_WINDOW"):
            match = re.search(r"window id # (0x[0-9a-fA-F]+)", line)
            if match and int(match.group(1), 16):
                active = match.group(1).lower()
        elif line.startswith("_NET_CLIENT_LIST"):
            clients = [item.lower() for item in re.findall(r"0x[0-9a-fA-F]+", line)]
    return active, clients


# ---------------------------------------------------------------- recorders

class _Range8(ctypes.Structure):
    _fields_ = [("first", ctypes.c_ubyte), ("last", ctypes.c_ubyte)]


class _Range16(ctypes.Structure):
    _fields_ = [("first", ctypes.c_ushort), ("last", ctypes.c_ushort)]


class _ExtRange(ctypes.Structure):
    _fields_ = [("ext_major", _Range8), ("ext_minor", _Range16)]


class _RecordRange(ctypes.Structure):
    _fields_ = [("core_requests", _Range8), ("core_replies", _Range8), ("ext_requests", _ExtRange),
                ("ext_replies", _ExtRange), ("delivered_events", _Range8), ("device_events", _Range8),
                ("errors", _Range8), ("client_started", ctypes.c_int), ("client_died", ctypes.c_int)]


class _InterceptData(ctypes.Structure):
    _fields_ = [("id_base", ctypes.c_ulong), ("server_time", ctypes.c_ulong), ("client_seq", ctypes.c_ulong),
                ("category", ctypes.c_int), ("client_swapped", ctypes.c_int),
                ("data", ctypes.POINTER(ctypes.c_ubyte)), ("data_len", ctypes.c_ulong)]


def record_input_events(out_path):
    """Block forever, appending one JSON line per device event (stopped by SIGTERM)."""
    x11 = ctypes.CDLL("libX11.so.6")
    xtst = ctypes.CDLL("libXtst.so.6")
    x11.XOpenDisplay.restype = ctypes.c_void_p
    x11.XOpenDisplay.argtypes = [ctypes.c_char_p]
    x11.XSync.argtypes = [ctypes.c_void_p, ctypes.c_int]
    x11.XkbKeycodeToKeysym.restype = ctypes.c_ulong
    x11.XkbKeycodeToKeysym.argtypes = [ctypes.c_void_p, ctypes.c_ubyte, ctypes.c_int, ctypes.c_int]
    x11.XKeysymToString.restype = ctypes.c_char_p
    x11.XKeysymToString.argtypes = [ctypes.c_ulong]
    xtst.XRecordAllocRange.restype = ctypes.POINTER(_RecordRange)
    xtst.XRecordCreateContext.restype = ctypes.c_ulong
    xtst.XRecordCreateContext.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.POINTER(ctypes.c_ulong),
                                          ctypes.c_int, ctypes.POINTER(ctypes.POINTER(_RecordRange)), ctypes.c_int]
    callback_type = ctypes.CFUNCTYPE(None, ctypes.c_void_p, ctypes.POINTER(_InterceptData))
    xtst.XRecordEnableContext.argtypes = [ctypes.c_void_p, ctypes.c_ulong, callback_type, ctypes.c_void_p]
    xtst.XRecordFreeData.argtypes = [ctypes.POINTER(_InterceptData)]

    display = os.environ.get("DISPLAY", ":0").encode()
    control, data = x11.XOpenDisplay(display), x11.XOpenDisplay(display)
    if not control or not data:
        raise SystemExit("cannot open X display " + display.decode())
    ranges = xtst.XRecordAllocRange()
    ranges.contents.device_events.first, ranges.contents.device_events.last = 2, 6  # KeyPress..MotionNotify
    clients = (ctypes.c_ulong * 1)(3)  # XRecordAllClients
    context = xtst.XRecordCreateContext(control, 0, clients, 1, (ctypes.POINTER(_RecordRange) * 1)(ranges), 1)
    if not context:
        raise SystemExit("XRecordCreateContext failed (RECORD extension missing?)")
    x11.XSync(control, 0)
    out = open(out_path, "a", buffering=1, encoding="utf-8")
    last_motion = [0.0]

    def on_event(_closure, pointer):
        try:
            item = pointer.contents
            if item.category != 0 or item.data_len * 4 < 32:  # XRecordFromServer, one 32-byte xEvent
                return
            raw = ctypes.string_at(item.data, 32)
            kind = EVENT_NAMES.get(raw[0] & 0x7F)
            if kind is None:
                return
            now = time.time()
            if kind == "motion":
                if now - last_motion[0] < 0.2:
                    return
                last_motion[0] = now
            x, y = struct.unpack_from("<hh", raw, 20)
            state = struct.unpack_from("<H", raw, 28)[0]
            event = {"t": round(now, 3), "server_ms": struct.unpack_from("<I", raw, 4)[0],
                     "type": kind, "x": x, "y": y, "state": state}
            if kind in ("key_press", "key_release"):
                event["keycode"] = raw[1]
                name = x11.XKeysymToString(x11.XkbKeycodeToKeysym(control, raw[1], 0, 1 if state & 1 else 0))
                event["keysym"] = name.decode(errors="replace") if name else None
            elif kind in ("button_press", "button_release"):
                event["button"] = raw[1]
            out.write(json.dumps(event, ensure_ascii=False) + "\n")
        finally:
            xtst.XRecordFreeData(pointer)

    keep_alive = callback_type(on_event)
    xtst.XRecordEnableContext(data, context, keep_alive, None)


def record_windows(out_path, interval):
    """Poll EWMH root properties; append focus/title/opened/closed lines (stopped by SIGTERM)."""
    out = open(out_path, "a", buffering=1, encoding="utf-8")
    known, focused, last_title_check = {}, None, 0.0

    def emit(kind, info, **extra):
        out.write(json.dumps({"t": round(time.time(), 3), "event": kind, **info, **extra}, ensure_ascii=False) + "\n")

    first = True
    while True:
        active, clients = root_windows()
        for window in clients:
            if window not in known:
                known[window] = window_info(window)
                if not first:
                    emit("opened", known[window])
        for window in [w for w in known if w not in clients]:
            emit("closed", known.pop(window))
        if first:
            emit("snapshot", {"windows": list(known.values()), "active": active})
            first = False
        if active != focused:
            info = known.get(active) or (window_info(active) if active else {"window": None, "app": "none", "title": None})
            if active:
                known[active] = info
            emit("focus", info)
            focused = active
        elif active and time.time() - last_title_check >= 1.0:
            last_title_check = time.time()
            info = window_info(active)
            if info.get("title") != known.get(active, {}).get("title"):
                known[active] = info
                emit("title", info)
        time.sleep(interval)


# ---------------------------------------------------------------- summary

def summarize(segment_dir, started=None, stopped=None):
    segment_dir = Path(segment_dir)
    events = list(read_jsonl(segment_dir / "input-events.jsonl"))
    windows = list(read_jsonl(segment_dir / "windows.jsonl"))
    focus = [w for w in windows if w.get("event") == "focus"]
    focus_times = [w["t"] for w in focus]
    end = stopped or max([e["t"] for e in events] + [w["t"] for w in windows] + [started or 0])

    def app_at(moment):
        index = bisect.bisect_right(focus_times, moment) - 1
        return focus[index].get("app", "unknown") if index >= 0 else "unknown"

    counts = Counter()
    clicks_by_app, keys_by_app = Counter(), Counter()
    for event in events:
        kind = event.get("type")
        if kind == "button_press":
            button = event.get("button")
            if button in SCROLL_BUTTONS:
                counts["scroll_steps"] += 1
            else:
                counts["clicks"] += 1
                counts[{1: "left_clicks", 2: "middle_clicks", 3: "right_clicks"}.get(button, "other_clicks")] += 1
                clicks_by_app[app_at(event["t"])] += 1
        elif kind == "key_press":
            keysym = event.get("keysym") or ""
            if MODIFIER_KEYS.match(keysym):
                continue
            counts["key_presses"] += 1
            keys_by_app[app_at(event["t"])] += 1
            if event.get("state", 0) & SHORTCUT_MASK:
                counts["shortcuts"] += 1
            elif keysym not in NON_TEXT_KEYS and not re.fullmatch(r"F\d+", keysym):
                counts["text_keys"] += 1
        elif kind == "motion":
            counts["motion_samples"] += 1
    time_by_app, switches, previous = Counter(), 0, None
    for index, item in enumerate(focus):
        app = item.get("app", "unknown")
        until = focus_times[index + 1] if index + 1 < len(focus) else end
        time_by_app[app] += max(0.0, until - item["t"])
        if previous is not None and app != previous and app != "none":
            switches += 1
        if app != "none":
            previous = app
    timeline = [{"t": w["t"], "app": w.get("app"), "title": w.get("title")} for w in focus]
    input_times = [e["t"] for e in events if e.get("type") != "motion"]
    return {
        "input_events": len(events),
        "clicks": counts["clicks"], "left_clicks": counts["left_clicks"],
        "right_clicks": counts["right_clicks"], "middle_clicks": counts["middle_clicks"],
        "scroll_steps": counts["scroll_steps"], "key_presses": counts["key_presses"],
        "text_keys": counts["text_keys"], "shortcuts": counts["shortcuts"],
        "motion_samples": counts["motion_samples"],
        "focus_changes": len(focus), "app_switches": switches,
        "apps_used": sorted({w.get("app") for w in windows if w.get("app") not in (None, "none")}),
        "windows_opened": sum(1 for w in windows if w.get("event") == "opened"),
        "seconds_by_focused_app": {app: round(value, 1) for app, value in time_by_app.most_common()},
        "clicks_by_app": dict(clicks_by_app.most_common()), "keys_by_app": dict(keys_by_app.most_common()),
        "first_input_at": utc(min(input_times)) if input_times else None,
        "last_input_at": utc(max(input_times)) if input_times else None,
        "gui_input_used": bool(counts["clicks"] or counts["key_presses"] or counts["scroll_steps"]),
        "focus_timeline": timeline[:2000],
    }


def probe_video(video):
    ffprobe = shutil.which("ffprobe")
    facts = {"file": video.name, "bytes": video.stat().st_size}
    if ffprobe:
        result = subprocess.run([ffprobe, "-v", "error", "-show_entries", "format=duration:stream=width,height,codec_name",
                                 "-of", "json", str(video)], capture_output=True, text=True, timeout=60)
        if result.returncode == 0:
            data = json.loads(result.stdout or "{}")
            stream = (data.get("streams") or [{}])[0]
            facts.update(duration_seconds=round(float(data.get("format", {}).get("duration", 0) or 0), 2),
                         width=stream.get("width"), height=stream.get("height"), codec=stream.get("codec_name"))
        else:
            facts["probe_error"] = (result.stderr or "")[-300:]
    digest = hashlib.sha256()
    with open(video, "rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            digest.update(block)
    facts["sha256"] = digest.hexdigest()
    return facts


# ---------------------------------------------------------------- commands

def finalize(state, reason, timeout=45.0):
    segment = Path(state["dir"])
    processes = state.get("processes", {})
    for name, process in processes.items():
        process["alive_at_stop"] = alive(process)
    # ffmpeg gets SIGINT to write its trailer; the Python recorders use the default SIGTERM action.
    for name, sig in (("video", signal.SIGINT), ("input_events", signal.SIGTERM), ("windows", signal.SIGTERM)):
        process = processes.get(name)
        if alive(process):
            try:
                os.kill(process["pid"], sig)
            except OSError:
                pass
    deadline = time.time() + timeout
    while time.time() < deadline and any(alive(p) for p in processes.values()):
        time.sleep(0.1)
    for name, process in processes.items():
        if alive(process):
            try:
                os.kill(process["pid"], signal.SIGKILL)
            except OSError:
                pass
            process["exit"] = "killed"
        else:
            process["exit"] = "stopped" if process.get("alive_at_stop") else "died_before_stop"
    stopped = time.time()
    if not segment.is_dir():
        # Harbor archived the directory before stop ran (no collect hook): nothing left to finalize here.
        note = {"t": utc(stopped), "segment": str(segment), "reason": reason, "note": "segment directory gone at stop"}
        with open(RUNTIME / "orphaned.jsonl", "a") as log:
            log.write(json.dumps(note) + "\n")
        return {**state, "status": "orphaned"}
    errors = list(state.get("errors", []))
    video = segment / "video.mp4"
    ffmpeg = shutil.which("ffmpeg")
    if video.is_file() and video.stat().st_size > 0 and ffmpeg:
        remuxed = segment / ".video.faststart.mp4"
        result = subprocess.run([ffmpeg, "-v", "error", "-y", "-i", str(video), "-c", "copy",
                                 "-movflags", "+faststart", str(remuxed)], capture_output=True, text=True, timeout=600)
        if result.returncode == 0 and remuxed.stat().st_size > 0:
            os.replace(remuxed, video)
            container = "mp4-faststart"
        else:
            remuxed.unlink(missing_ok=True)
            container = "mp4-fragmented"
            errors.append("remux failed, kept fragmented MP4: " + (result.stderr or "")[-300:])
        state["video"] = {**probe_video(video), "container": container}
    else:
        state["video"] = None
        errors.append("no video recorded; see ffmpeg.log")
    state.update(status="finalized", stop_reason=reason, stopped_at=utc(stopped), stopped_unix=round(stopped, 3),
                 duration_seconds=round(stopped - state["started_unix"], 1), errors=errors,
                 summary=summarize(segment, state["started_unix"], stopped))
    write_json(segment / "segment.json", state)
    return state


def command_start(args):
    if not STEP_NAME.match(args.step):
        print(json.dumps({"ok": False, "error": "invalid --step"}))
        return 2
    if os.environ.get("CUA_TRAJECTORY", "1") == "0":
        return report({"ok": True, "status": "disabled", "reason": "CUA_TRAJECTORY=0"})
    try:
        RUNTIME.mkdir(mode=0o700, parents=True, exist_ok=True)
        active = read_json(RUNTIME / "active.json")
        if active:
            if active.get("step") == args.step and any(alive(p) for p in active.get("processes", {}).values()):
                return report({"ok": True, "status": "already_recording", "dir": active["dir"]})
            finalize(active, reason="superseded_by_next_start", timeout=20.0)
            (RUNTIME / "active.json").unlink(missing_ok=True)
        root = Path(args.out_root)
        root.mkdir(parents=True, exist_ok=True)
        if args.prune_finalized:
            # Harbor resume mode copies /logs/agent into steps/<previous>/agent and keeps it in place;
            # finished segments are already archived there, so drop the live copies.
            for old in root.iterdir():
                if old.is_dir() and old.name != args.step and (read_json(old / "segment.json") or {}).get("status") == "finalized":
                    shutil.rmtree(old, ignore_errors=True)
        segment, suffix = root / args.step, 2
        while segment.exists():
            segment, suffix = root / f"{args.step}-{suffix}", suffix + 1
        segment.mkdir(parents=True)
        display = os.environ.get("DISPLAY", ":0")
        width, height = display_size(display)
        me = str(Path(__file__).resolve())
        started = time.time()
        processes, errors = {}, []
        ffmpeg = shutil.which("ffmpeg")
        if ffmpeg:
            processes["video"] = spawn([
                ffmpeg, "-hide_banner", "-loglevel", "warning", "-nostdin", "-y",
                "-f", "x11grab", "-framerate", str(args.fps), "-video_size", f"{width}x{height}", "-draw_mouse", "1",
                "-i", display, "-t", str(args.max_seconds), "-an", "-c:v", "libx264", "-preset", "veryfast",
                "-crf", str(args.crf), "-pix_fmt", "yuv420p", "-g", str(args.fps * 2), "-threads", "2",
                # Fragment every keyframe (2 s) and flush each write, so a hard kill loses at most ~2 s.
                "-movflags", "+frag_keyframe+empty_moov+default_base_moof", "-flush_packets", "1",
                str(segment / "video.mp4"),
            ], segment / "ffmpeg.log")
        else:
            errors.append("ffmpeg not installed: no video")
        processes["input_events"] = spawn([sys.executable, me, "_events", "--out", str(segment / "input-events.jsonl")],
                                          segment / "input-events.log")
        processes["windows"] = spawn([sys.executable, me, "_windows", "--out", str(segment / "windows.jsonl"),
                                      "--interval", str(args.window_interval)], segment / "windows.log")
        state = {
            "schema": SCHEMA, "recorder_sha256": hashlib.sha256(Path(me).read_bytes()).hexdigest(),
            "status": "recording", "step": args.step, "dir": str(segment),
            "started_at": utc(started), "started_unix": round(started, 3), "video_started_unix": round(started, 3),
            "display": display, "width": width, "height": height, "fps": args.fps, "crf": args.crf,
            "max_seconds": args.max_seconds, "processes": processes, "errors": errors,
            "scope": "X11 desktop of the agent container only; observational, agent-writable, not tamper-proof",
        }
        write_json(segment / "segment.json", state)
        write_json(RUNTIME / "active.json", state)
        time.sleep(1.5)
        for name, process in processes.items():
            if not alive(process):
                errors.append(f"{name} exited right after start; see its log in the segment directory")
        if errors:
            write_json(segment / "segment.json", state)
            write_json(RUNTIME / "active.json", state)
        return report({"ok": not errors, "status": "recording", "dir": str(segment), "errors": errors})
    except Exception as exc:  # never fail the Harbor healthcheck because of recording
        return report({"ok": False, "status": "start_failed", "error": f"{type(exc).__name__}: {exc}"})


def command_stop(args):
    try:
        active = read_json(RUNTIME / "active.json")
        if not active:
            return report({"ok": False, "status": "no_active_segment"})
        state = finalize(active, reason="stop", timeout=args.timeout)
        (RUNTIME / "active.json").unlink(missing_ok=True)
        summary = state.get("summary") or {}
        return report({"ok": state.get("status") == "finalized", "status": state.get("status"), "dir": state["dir"],
                       "video": state.get("video"), "errors": state.get("errors"),
                       "counts": {key: summary.get(key) for key in ("clicks", "key_presses", "scroll_steps", "app_switches")}})
    except Exception as exc:
        return report({"ok": False, "status": "stop_failed", "error": f"{type(exc).__name__}: {exc}"})


def command_status(_args):
    active = read_json(RUNTIME / "active.json")
    if not active:
        return report({"ok": True, "status": "idle"})
    return report({"ok": True, "status": "recording", "step": active["step"], "dir": active["dir"],
                   "elapsed_seconds": round(time.time() - active["started_unix"], 1),
                   "processes_alive": {name: alive(p) for name, p in active.get("processes", {}).items()}})


def command_summarize(args):
    state = read_json(Path(args.dir) / "segment.json") or {}
    return report(summarize(args.dir, state.get("started_unix"), state.get("stopped_unix")))


def command_selftest(args):
    """Drive a private Xvfb display with xdotool and check that the recorder sees it."""
    display, me = args.display, str(Path(__file__).resolve())
    work = Path(tempfile.mkdtemp(prefix="cua-trajectory-selftest-"))
    env = dict(os.environ, DISPLAY=display, CUA_TRAJECTORY_RUNTIME=str(work / "runtime"))
    helpers = []

    def background(*command):
        helpers.append(subprocess.Popen(command, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))

    def xdo(*arguments):
        subprocess.run(["xdotool", *arguments], env=env, check=True, timeout=20, capture_output=True)

    result = {"ok": False, "work_dir": str(work)}
    try:
        background("Xvfb", display, "-screen", "0", "1280x800x24", "-nolisten", "tcp")
        for _ in range(50):
            if subprocess.run(["xdpyinfo"], env=env, capture_output=True).returncode == 0:
                break
            time.sleep(0.2)
        background("fluxbox")
        background("xterm", "-T", "selftest-term", "-geometry", "80x20+40+60")
        background("xmessage", "-geometry", "+760+420", "selftest message window")
        time.sleep(2.5)
        start = json.loads(subprocess.run([sys.executable, me, "start", "--step", "selftest", "--out-root",
                                           str(work / "segments")], env=env, capture_output=True, text=True,
                                          timeout=60).stdout)
        time.sleep(1.0)
        xdo("mousemove", "200", "160", "click", "1")
        xdo("type", "--delay", "40", "hello world")
        xdo("key", "ctrl+l")
        xdo("click", "4")
        xdo("mousemove", "800", "445", "click", "1")
        time.sleep(1.2)
        xdo("mousemove", "220", "180", "click", "1")
        xdo("key", "Return")
        time.sleep(2.5)
        stop = json.loads(subprocess.run([sys.executable, me, "stop"], env=env, capture_output=True, text=True,
                                         timeout=180).stdout)
        state = read_json(Path(start["dir"]) / "segment.json") or {}
        summary, video = state.get("summary") or {}, state.get("video") or {}
        checks = {
            "start_ok": start.get("ok") is True, "stop_ok": stop.get("ok") is True,
            "finalized": state.get("status") == "finalized",
            "clicks>=3": summary.get("clicks", 0) >= 3, "text_keys>=11": summary.get("text_keys", 0) >= 11,
            "shortcuts>=1": summary.get("shortcuts", 0) >= 1, "scroll>=1": summary.get("scroll_steps", 0) >= 1,
            "app_switches>=2": summary.get("app_switches", 0) >= 2,
            "apps_include_xterm_xmessage": {"xterm", "xmessage"} <= set(summary.get("apps_used", [])),
            "video_seconds>=4": (video.get("duration_seconds") or 0) >= 4,
            "video_faststart": video.get("container") == "mp4-faststart",
        }
        result.update(ok=all(checks.values()), checks=checks, segment=start.get("dir"),
                      summary={k: summary.get(k) for k in ("clicks", "key_presses", "text_keys", "shortcuts",
                                                           "scroll_steps", "app_switches", "apps_used")},
                      video=video, errors=state.get("errors"))
    except Exception as exc:
        result["error"] = f"{type(exc).__name__}: {exc}"
    finally:
        for helper in reversed(helpers):
            helper.terminate()
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["ok"] else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="action", required=True)
    start = sub.add_parser("start")
    start.add_argument("--step", required=True)
    start.add_argument("--out-root", default=DEFAULT_ROOT)
    start.add_argument("--fps", type=int, default=int(os.environ.get("CUA_TRAJECTORY_FPS", "8")))
    start.add_argument("--crf", type=int, default=int(os.environ.get("CUA_TRAJECTORY_CRF", "28")))
    start.add_argument("--max-seconds", type=int, default=int(os.environ.get("CUA_TRAJECTORY_MAX_SECONDS", "10800")))
    start.add_argument("--window-interval", type=float, default=0.5)
    start.add_argument("--prune-finalized", action="store_true")
    stop = sub.add_parser("stop")
    stop.add_argument("--timeout", type=float, default=45.0)
    sub.add_parser("status")
    summarize_parser = sub.add_parser("summarize")
    summarize_parser.add_argument("dir")
    selftest = sub.add_parser("selftest")
    selftest.add_argument("--display", default=":97")
    events = sub.add_parser("_events")
    events.add_argument("--out", required=True)
    windows = sub.add_parser("_windows")
    windows.add_argument("--out", required=True)
    windows.add_argument("--interval", type=float, default=0.5)
    args = parser.parse_args()
    if args.action == "start":
        if not 1 <= args.fps <= 30 or not 15 <= args.crf <= 40 or not 60 <= args.max_seconds <= 86400:
            parser.error("fps 1-30, crf 15-40, max-seconds 60-86400")
        return command_start(args)
    if args.action == "_events":
        record_input_events(args.out)
        return 0
    if args.action == "_windows":
        record_windows(args.out, max(0.2, args.interval))
        return 0
    return {"stop": command_stop, "status": command_status, "summarize": command_summarize,
            "selftest": command_selftest}[args.action](args)


if __name__ == "__main__":
    raise SystemExit(main())
