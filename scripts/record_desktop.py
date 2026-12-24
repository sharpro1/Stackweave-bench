#!/usr/bin/env python3
"""Control/export the recorder inside a CUA container, never the host screen."""
import argparse
import hashlib
import html
import json
import subprocess
from pathlib import Path


REMOTE = "/logs/agent/cua/recording"


def run(*args):
    return subprocess.run(args, check=True, text=True, capture_output=True).stdout


def render_player(directory, title, kind):
    """An offline player; chapters are embedded so file:// also works."""
    metadata = json.loads((directory / "metadata.json").read_text())
    if metadata.get("status") != "completed":
        raise ValueError("Recording is not finalized; inspect metadata.json before sharing.")
    chapters_path = directory / "chapters.jsonl"
    chapters = [json.loads(line) for line in chapters_path.read_text().splitlines() if line.strip()] if chapters_path.exists() else []
    video = directory / "video.mp4"
    hasher = hashlib.sha256()
    with video.open('rb') as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b''):
            hasher.update(chunk)
    digest = hasher.hexdigest()
    if digest != metadata.get("video", {}).get("sha256"):
        raise ValueError("Exported video checksum differs from recorder metadata.")
    (directory / "presentation.json").write_text(json.dumps({"title": title, "kind": kind,
        "note": "Reference solution demonstration; not a measured model trial." if kind == "reference-demo" else "Desktop recording; see trial artifacts for outcome.",
        "video_sha256": digest}, ensure_ascii=False, indent=2) + "\n")
    data = json.dumps({"chapters": chapters, "metadata": metadata}, ensure_ascii=False).replace("</", "<\\/")
    label = "参考解演示 · 非模型评测成绩" if kind == "reference-demo" else "桌面执行录像 · 以 trial 结果为准"
    page = '''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>__TITLE__</title><style>
*{box-sizing:border-box}body{margin:0;background:#101321;color:#f0f2fc;font:16px system-ui,sans-serif}main{max-width:1440px;margin:auto;padding:36px}
header{display:flex;justify-content:space-between;align-items:center;gap:16px}h1{margin:8px 0;font-size:27px}p{color:#aeb8d1;line-height:1.6}.eyebrow{color:#9c9afc;font-size:12px;letter-spacing:2px}
.badge{background:#282643;color:#d5cbff;border:1px solid #454265;border-radius:20px;padding:9px 14px;font-size:13px}
.layout{display:grid;grid-template-columns:minmax(0,1fr) 260px;gap:24px;margin-top:24px}video{display:block;width:100%;background:#050712;border:1px solid #30374c;border-radius:12px}
aside{background:#191e30;border:1px solid #30374c;border-radius:12px;padding:20px}h2{font-size:16px;margin-top:0}button{display:block;width:100%;text-align:left;color:#dfe5fa;background:transparent;border:0;border-bottom:1px solid #30374c;padding:14px 0;cursor:pointer;line-height:1.5}button:hover{color:#b8b0ff}
small{color:#8291b3}footer{font-size:13px;color:#8d9cba;margin-top:18px}a{color:#b7b8ff}@media(max-width:900px){main{padding:20px}.layout{grid-template-columns:1fr}header{display:block}}
</style><main><header><div><div class="eyebrow">CUA / DESKTOP DEVELOPMENT</div><h1>__TITLE__</h1><p>Linux 虚拟桌面原始录像 · 任务操作与开发过程</p></div><div class="badge">__LABEL__</div></header>
<div class="layout"><section><video controls preload="metadata" src="video.mp4" poster="poster.png"></video><footer id="meta"></footer></section><aside><h2>执行章节</h2><div id="chapters"></div><p><small>点击章节定位。可通过播放器调整速度；原始 MP4 保留实际执行时长。</small></p></aside></div>
<footer>仅采集测试容器的 X11 显示，不依赖 macOS 前台窗口或录屏权限。<a href="video.mp4" download>下载 MP4</a> · <a href="metadata.json">录制元数据</a></footer></main>
<script>const data=__DATA__,v=document.querySelector('video');
for(const c of data.chapters){const b=document.createElement('button');const s=Number(c.elapsed_seconds??c.offset_seconds??c.seconds??0);b.textContent=`${Math.floor(s/60)}:${String(Math.floor(s%60)).padStart(2,'0')}  ${c.label}`;b.onclick=()=>{v.currentTime=s;v.play()};document.querySelector('#chapters').append(b)}
v.onloadedmetadata=()=>{document.querySelector('#meta').textContent=`${v.videoWidth} × ${v.videoHeight}  ·  ${v.duration.toFixed(1)} 秒  ·  容器内连续采集`};</script></html>'''
    page = page.replace("__TITLE__", html.escape(title)).replace("__LABEL__", label).replace("__DATA__", data)
    (directory / "index.html").write_text(page)


def export_recording(container, remote, destination, title, kind):
    destination = Path(destination).resolve()
    if destination.exists():
        raise ValueError(f"Export directory already exists: {destination}")
    destination.mkdir(parents=True)
    run("docker", "cp", f"{container}:{remote}/.", str(destination))
    if not (destination / "video.mp4").is_file():
        raise ValueError("No finalized video.mp4 found; stop the recorder before exporting.")
    # ffmpeg is inside the container, so the host needs no media packages.
    run("docker", "exec", container, "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
        "-ss", "0", "-i", remote + "/video.mp4", "-frames:v", "1", remote + "/poster.png")
    run("docker", "cp", f"{container}:{remote}/poster.png", str(destination / "poster.png"))
    render_player(destination, title, kind)
    return str(destination / "index.html")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("start", "status", "stop", "mark", "export"))
    parser.add_argument("container")
    parser.add_argument("--output-dir", default=REMOTE, help="Directory inside the container")
    parser.add_argument("--export", dest="destination", help="New local directory for a replay bundle")
    parser.add_argument("--label")
    parser.add_argument("--fps", type=int, default=12)
    parser.add_argument("--max-duration", type=int, default=1800)
    parser.add_argument("--title", default="Taskboard：全栈开发执行过程")
    parser.add_argument("--kind", choices=("reference-demo", "trial"), default="trial")
    args = parser.parse_args()
    if args.action == "mark" and not args.label:
        parser.error("mark requires --label")
    if args.action == "export" and not args.destination:
        parser.error("export requires --export")
    if args.destination and args.action not in ("stop", "export"):
        parser.error("--export can only be used with stop or export")
    try:
        if args.action != "export":
            command = ["docker", "exec", args.container, "python3", "/app/recorder.py", args.action, "--output-dir", args.output_dir]
            if args.action == "start":
                command += ["--fps", str(args.fps), "--max-duration", str(args.max_duration)]
            if args.action == "mark":
                command += ["--label", args.label]
            print(run(*command).strip())
        else:
            # Idempotent stop ensures MP4 finalization even after an auto-limit.
            print(run("docker", "exec", args.container, "python3", "/app/recorder.py", "stop", "--output-dir", args.output_dir).strip())
        if args.destination:
            print(export_recording(args.container, args.output_dir, args.destination, args.title, args.kind))
    except (subprocess.CalledProcessError, ValueError) as exc:
        parser.exit(1, (getattr(exc, "stderr", None) or getattr(exc, "stdout", None) or str(exc)) + "\n")


if __name__ == "__main__":
    main()
