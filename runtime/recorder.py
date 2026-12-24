#!/usr/bin/env python3
"""Record the container's X11 desktop without capturing the host computer.

Examples:
  recorder.py start --output-dir /logs/agent/cua/recording --max-duration 1800
  recorder.py mark --output-dir /logs/agent/cua/recording --label 'Browser check'
  recorder.py stop --output-dir /logs/agent/cua/recording

Requires Linux, Python 3.9+, ffmpeg (x11grab/libx264), and ffprobe. The detached
supervisor owns its encoder. Control commands never signal a PID from a stale
file without checking its identity and opening a Linux pidfd.
"""

import argparse
import hashlib
import json
import math
import os
import select
import shutil
import signal
import subprocess
import sys
import time
import uuid
from datetime import datetime, timezone
from fractions import Fraction
from pathlib import Path


TERMINAL = {"completed", "failed"}
SOURCE = {
    "kind": "container_x11_desktop",
    "capture": "ffmpeg x11grab",
    "timeline": "original elapsed time; no playback speed changes",
    "chapter_clock": "monotonic elapsed seconds since encoder launch; includes startup latency",
    "scope": "X11 desktop including applications and pointer; excludes host desktop",
    "audio": False,
}


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def save_metadata(directory, state):
    temporary = directory / (".metadata-" + uuid.uuid4().hex + ".tmp")
    temporary.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n")
    temporary.replace(directory / "metadata.json")


def read_metadata(directory):
    return json.loads((directory / "metadata.json").read_text())


def process_identity(pid):
    """PID start time + boot + uid identify a process across PID reuse."""
    proc = Path("/proc") / str(pid)
    stat = (proc / "stat").read_text().rsplit(")", 1)[1].split()
    if stat[0] == "Z":
        raise ProcessLookupError("recorder process has exited")
    return {
        "pid": pid,
        "start_ticks": stat[19],
        "uid": proc.stat().st_uid,
        "boot_id": Path("/proc/sys/kernel/random/boot_id").read_text().strip(),
    }


def owns_worker(state):
    try:
        identity = state["worker"]
        if process_identity(identity["pid"]) != identity:
            return False
        arguments = (Path("/proc") / str(identity["pid"]) / "cmdline").read_bytes().split(b"\0")
        return b"_record" in arguments and state["session_id"].encode() in arguments
    except (OSError, KeyError, ProcessLookupError):
        return False


def signal_worker(state):
    """Bind to a process before verifying it, closing the PID reuse race."""
    if not hasattr(os, "pidfd_open") or not hasattr(signal, "pidfd_send_signal"):
        raise RuntimeError("safe stop requires Linux pidfd support")
    identity = state.get("worker", {})
    if not identity:
        raise RuntimeError("recorder has no worker identity")
    descriptor = os.pidfd_open(identity["pid"])
    try:
        if not owns_worker(state):
            raise RuntimeError("worker identity mismatch; no process was signalled")
        signal.pidfd_send_signal(descriptor, signal.SIGINT)
    finally:
        os.close(descriptor)


def status(directory):
    state = read_metadata(directory)
    if state["status"] not in TERMINAL and not owns_worker(state):
        state = dict(state, status="orphaned", error="recorder worker is not running; video is not verified")
    return state


def inspect_video(directory, probe_binary):
    video = directory / "video.mp4"
    result = subprocess.run(
        [probe_binary, "-v", "error", "-show_format", "-show_streams", "-of", "json", str(video)],
        check=True, capture_output=True, text=True, timeout=30,
    )
    probe = json.loads(result.stdout)
    streams = [stream for stream in probe.get("streams", []) if stream.get("codec_type") == "video"]
    if len(streams) != 1 or streams[0].get("codec_name") != "h264":
        raise RuntimeError("recording is not a single H.264 video stream")
    stream = streams[0]
    duration = float(stream.get("duration", probe.get("format", {}).get("duration", 0)))
    fps = float(Fraction(stream.get("avg_frame_rate", "0")))
    frames = int(stream.get("nb_frames", 0))
    if not math.isfinite(duration) or duration <= 0 or fps <= 0 or frames <= 0:
        raise RuntimeError("recording has no valid duration, frame rate, or frames")
    if stream.get("pix_fmt") != "yuv420p" or stream.get("width", 0) <= 0 or stream.get("height", 0) <= 0:
        raise RuntimeError("recording has an unsupported pixel format or dimensions")
    digest = hashlib.sha256()
    with video.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return {
        "file": "video.mp4", "bytes": video.stat().st_size, "sha256": digest.hexdigest(),
        "duration_seconds": duration, "fps": fps, "frame_count": frames,
        "width": stream["width"], "height": stream["height"],
        "codec": stream["codec_name"], "pixel_format": stream["pix_fmt"],
    }


def record(directory, session_id):
    state = read_metadata(directory)
    if state["session_id"] != session_id or state["status"] != "starting":
        raise RuntimeError("invalid recorder session")
    requested_stop = False

    def request_stop(_signal, _frame):
        nonlocal requested_stop
        requested_stop = True

    signal.signal(signal.SIGINT, request_stop)
    signal.signal(signal.SIGTERM, request_stop)
    state["worker"] = process_identity(os.getpid())
    save_metadata(directory, state)
    options = state["requested"]
    encoder = None
    try:
        command = [
            state["ffmpeg_binary"], "-hide_banner", "-loglevel", "warning", "-nostdin", "-n",
            "-f", "x11grab", "-framerate", str(options["fps"]),
            "-video_size", f'{options["width"]}x{options["height"]}', "-draw_mouse", "1",
            "-i", options["display"], "-t", str(options["max_duration_seconds"]),
            "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
            "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-fps_mode", "cfr",
            "-stats_period", "0.25", "-progress", "pipe:1", str(directory / "video.mp4"),
        ]
        state["capture_started_at"] = utc_now()
        state["capture_started_monotonic"] = time.monotonic()
        save_metadata(directory, state)
        with (directory / "ffmpeg.log").open("xb") as log:
            encoder = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=log)
            state["encoder_pid"] = encoder.pid
            save_metadata(directory, state)
            pending = b""
            stopping_at = None
            watchdog_at = time.monotonic() + options["max_duration_seconds"] + 15
            while encoder.poll() is None:
                now = time.monotonic()
                if now >= watchdog_at:
                    requested_stop = True
                    state["stop_reason"] = "wall_time_limit"
                if requested_stop and stopping_at is None:
                    encoder.send_signal(signal.SIGINT)
                    stopping_at = now
                    state["status"] = "stopping"
                    state.setdefault("stop_reason", "requested")
                    save_metadata(directory, state)
                if stopping_at is not None and now - stopping_at > 30:
                    encoder.kill()
                    encoder.wait()
                    raise RuntimeError("encoder did not finalize within 30 seconds; recording is incomplete")
                if select.select([encoder.stdout], [], [], 0.2)[0]:
                    pending += os.read(encoder.stdout.fileno(), 65536)
                    while b"\n" in pending:
                        line, pending = pending.split(b"\n", 1)
                        if line.startswith(b"frame=") and int(line[6:]) > 0 and state["status"] == "starting":
                            state["status"] = "recording"
                            state["first_frame_observed_at"] = utc_now()
                            save_metadata(directory, state)
            result = encoder.wait()
        state["encoder_exit_code"] = result
        if result != 0 and not (requested_stop and result == 255):
            raise RuntimeError(f"ffmpeg exited with code {result}; see ffmpeg.log")
        state["video"] = inspect_video(directory, state["ffprobe_binary"])
        if (state["video"]["width"], state["video"]["height"]) != (options["width"], options["height"]):
            raise RuntimeError("video dimensions differ from the requested capture")
        state.update(status="completed", stop_reason=state.get("stop_reason", "duration_limit"))
    except Exception as exc:
        if encoder is not None and encoder.poll() is None:
            encoder.send_signal(signal.SIGINT)
            try:
                encoder.wait(timeout=30)
            except subprocess.TimeoutExpired:
                encoder.kill()
                encoder.wait()
        state.update(status="failed", error=str(exc))
    finally:
        state["finished_at"] = utc_now()
        state["wall_elapsed_seconds"] = round(time.monotonic() - state.get("capture_started_monotonic", time.monotonic()), 3)
        save_metadata(directory, state)
    return state


def start(args):
    if sys.platform != "linux" or not hasattr(os, "pidfd_open") or not hasattr(signal, "pidfd_send_signal"):
        raise RuntimeError("recording must run inside the Linux desktop container with pidfd support")
    if not 1 <= args.fps <= 60 or not 1 <= args.max_duration <= 14400:
        raise ValueError("fps must be 1–60; max-duration must be 1–14400 seconds")
    if min(args.width, args.height) < 2 or max(args.width, args.height) > 8192 or args.width % 2 or args.height % 2:
        raise ValueError("width and height must be even integers between 2 and 8192")
    ffmpeg, ffprobe = shutil.which("ffmpeg"), shutil.which("ffprobe")
    if not ffmpeg or not ffprobe:
        raise RuntimeError("ffmpeg and ffprobe must be installed in the desktop container")
    directory = args.output_dir
    directory.mkdir(mode=0o700, parents=True, exist_ok=False)
    state = {
        "schema_version": 1, "session_id": uuid.uuid4().hex, "status": "starting",
        "created_at": utc_now(), "output_dir": str(directory), "source": SOURCE,
        "requested": {"display": args.display, "fps": args.fps, "width": args.width,
                      "height": args.height, "max_duration_seconds": args.max_duration},
        "ffmpeg_binary": ffmpeg, "ffprobe_binary": ffprobe,
    }
    save_metadata(directory, state)
    (directory / "chapters.jsonl").touch(mode=0o600, exist_ok=False)
    with (directory / "worker.log").open("xb") as log:
        subprocess.Popen(
            [sys.executable, str(Path(__file__).resolve()), "_record", "--output-dir", str(directory),
             "--session-id", state["session_id"]],
            stdin=subprocess.DEVNULL, stdout=log, stderr=log, start_new_session=True, close_fds=True,
        )
    deadline = time.monotonic() + 20
    while time.monotonic() < deadline:
        state = read_metadata(directory)
        if state["status"] != "starting":
            return state
        time.sleep(0.1)
    if owns_worker(state):
        signal_worker(state)
    raise RuntimeError("encoder did not produce its first frame within 20 seconds; stop requested; inspect metadata.json and ffmpeg.log")


def stop(directory, timeout):
    state = status(directory)
    if state["status"] in TERMINAL:
        return state
    if state["status"] == "orphaned":
        raise RuntimeError(state["error"])
    try:
        signal_worker(state)
    except ProcessLookupError:
        state = read_metadata(directory)
        if state["status"] in TERMINAL:
            return state
        raise
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        state = read_metadata(directory)
        if state["status"] in TERMINAL:
            return state
        time.sleep(0.1)
    raise RuntimeError("stop is still finalizing; use status to inspect the recording")


def mark(directory, label):
    if not label.strip() or len(label) > 500:
        raise ValueError("chapter label must contain 1–500 characters")
    state = status(directory)
    if state["status"] != "recording":
        raise RuntimeError("chapters can only be added while recording")
    item = {"time": utc_now(), "elapsed_seconds": round(time.monotonic() - state["capture_started_monotonic"], 3),
            "label": label, "session_id": state["session_id"]}
    # One O_APPEND write keeps parallel chapter entries separate.
    descriptor = os.open(directory / "chapters.jsonl", os.O_WRONLY | os.O_APPEND)
    try:
        os.write(descriptor, (json.dumps(item, ensure_ascii=False) + "\n").encode())
    finally:
        os.close(descriptor)
    return {"status": "marked", "chapter": item}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    subparsers = parser.add_subparsers(dest="action", required=True)
    for name in ("start", "status", "stop", "mark", "_record"):
        command = subparsers.add_parser(name)
        command.add_argument("--output-dir", required=True, type=lambda value: Path(value).expanduser().resolve())
        if name == "start":
            command.add_argument("--display", default=os.environ.get("DISPLAY", ":104"))
            command.add_argument("--fps", type=int, default=12)
            command.add_argument("--width", type=int, default=1280)
            command.add_argument("--height", type=int, default=800)
            command.add_argument("--max-duration", type=int, default=1800)
        elif name == "stop":
            command.add_argument("--timeout", type=float, default=40)
        elif name == "mark":
            command.add_argument("--label", required=True)
        elif name == "_record":
            command.add_argument("--session-id", required=True)
    args = parser.parse_args()
    try:
        if args.action == "start":
            result = start(args)
        elif args.action == "status":
            result = status(args.output_dir)
        elif args.action == "stop":
            if not 1 <= args.timeout <= 120:
                raise ValueError("timeout must be between 1 and 120 seconds")
            result = stop(args.output_dir, args.timeout)
        elif args.action == "mark":
            result = mark(args.output_dir, args.label)
        else:
            result = record(args.output_dir, args.session_id)
        ok = result.get("status") not in ("failed", "orphaned")
        print(json.dumps({"ok": ok, **result}, ensure_ascii=False))
        return 0 if ok else 1
    except (OSError, ValueError, RuntimeError, KeyError, subprocess.SubprocessError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
