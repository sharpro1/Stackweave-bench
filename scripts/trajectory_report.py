#!/usr/bin/env python3
"""Build a per-step trajectory report for Harbor trials of multi-step CUA tasks.

  python3 scripts/trajectory_report.py jobs/<job>            # every trial in the job
  python3 scripts/trajectory_report.py jobs/<job>/<trial>    # one trial

For each trial writes <trial>/trajectory/:
  index.html        offline viewer: per-step video, input/focus timeline, tool calls
  trajectory.json   per-step merge of the desktop recording (cua_trajectory.py segment),
                    the agent's own log (Harbor ATIF trajectory.json: tool calls, tokens),
                    the gui.py helper log, timings and verifier rewards
Uses only the Python standard library; videos are linked, not copied.
"""

import argparse
import html
import json
import os
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "runtime" / "trajectory"))
from cua_trajectory import summarize  # noqa: E402


def load(path, default=None):
    try:
        return json.loads(Path(path).read_text())
    except (OSError, ValueError):
        return default


def stamp(value):
    if not value:
        return None
    return datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp()


def atif_summary(path):
    data = load(path)
    if not isinstance(data, dict):
        return None
    tool_calls, messages = [], 0
    for step in data.get("steps") or []:
        if step.get("source") == "agent":
            messages += 1
            for call in step.get("tool_calls") or []:
                arguments = call.get("arguments")
                text = arguments if isinstance(arguments, str) else json.dumps(arguments, ensure_ascii=False)
                tool_calls.append({"t": stamp(step.get("timestamp")), "tool": call.get("function_name"),
                                   "arguments": text[:600]})
    metrics = data.get("final_metrics") or {}
    by_tool = {}
    for call in tool_calls:
        by_tool[call["tool"]] = by_tool.get(call["tool"], 0) + 1
    return {"file": str(path), "agent": data.get("agent"), "agent_messages": messages,
            "tool_call_count": len(tool_calls), "tool_calls_by_name": by_tool, "tool_calls": tool_calls,
            "tokens": {key: metrics.get(key) for key in ("total_prompt_tokens", "total_completion_tokens",
                                                       "total_cached_tokens", "total_cost_usd", "total_steps")}}


def gui_helper_summary(path):
    actions = []
    try:
        for line in Path(path).read_text(errors="replace").splitlines():
            try:
                item = json.loads(line)
                actions.append({"t": stamp(item.get("time")), "action": item.get("action"), "args": item.get("args")})
            except ValueError:
                continue
    except OSError:
        return None
    counts = {}
    for action in actions:
        counts[action["action"]] = counts.get(action["action"], 0) + 1
    return {"file": str(path), "count": len(actions), "by_action": counts, "actions": actions}


def step_report(trial, step_result):
    name = step_result["step_name"]
    agent_dir = trial / "steps" / name / "agent"
    segments = []
    for segment_json in sorted((agent_dir / "cua" / "trajectory").glob("*/segment.json")):
        state = load(segment_json, {})
        segment = segment_json.parent
        summary = state.get("summary") or summarize(segment, state.get("started_unix"))  # killed segments
        video = segment / "video.mp4"
        segments.append({"dir": str(segment), "status": state.get("status"), "stop_reason": state.get("stop_reason"),
                         "started_unix": state.get("started_unix"), "duration_seconds": state.get("duration_seconds"),
                         "video": str(video) if video.is_file() else None, "video_facts": state.get("video"),
                         "errors": state.get("errors"), "summary": summary})
    agent_exec = step_result.get("agent_execution") or {}
    verifier = step_result.get("verifier_result") or {}
    exception = step_result.get("exception_info")
    return {
        "step": name,
        "agent_started_unix": stamp(agent_exec.get("started_at")),
        "agent_seconds": round(stamp(agent_exec["finished_at"]) - stamp(agent_exec["started_at"]), 1)
        if agent_exec.get("started_at") and agent_exec.get("finished_at") else None,
        "rewards": verifier.get("rewards"),
        "exception": (exception or {}).get("exception_type") if exception else None,
        "desktop_recording": segments,
        "agent_log": atif_summary(agent_dir / "trajectory.json"),
        "gui_helper": gui_helper_summary(agent_dir / "cua" / "gui-actions.jsonl"),
    }


def render(trial_name, report, out_dir):
    def rel(path):
        return os.path.relpath(path, out_dir) if path else None

    blocks = []
    for step in report["steps"]:
        rewards = step["rewards"] or {}
        head = (f'<h2>{html.escape(step["step"])} <small>reward {html.escape(json.dumps(rewards))}'
                f' · agent {step["agent_seconds"]} s{" · exception " + html.escape(step["exception"]) if step["exception"] else ""}</small></h2>')
        parts = [head]
        for segment in step["desktop_recording"]:
            summary = segment["summary"] or {}
            facts = (f'clicks {summary.get("clicks")} · keys {summary.get("key_presses")} '
                     f'(text {summary.get("text_keys")}, shortcuts {summary.get("shortcuts")}) · scroll {summary.get("scroll_steps")} · '
                     f'app switches {summary.get("app_switches")} · apps {", ".join(summary.get("apps_used") or [])} · '
                     f'status {segment["status"]}')
            video_id = f'v{abs(hash(segment["dir"])) % 10**8}'
            if segment["video"]:
                parts.append(f'<video id="{video_id}" controls preload="metadata" src="{html.escape(rel(segment["video"]))}"></video>')
            else:
                parts.append("<p><em>no video</em></p>")
            parts.append(f"<p>{html.escape(facts)}</p>")
            origin = segment["started_unix"] or 0
            rows = []
            for item in summary.get("focus_timeline") or []:
                offset = max(0.0, item["t"] - origin)
                rows.append(f'<li><a href="#" onclick="seek(\'{video_id}\',{offset:.1f});return false">{offset:7.1f}s</a> '
                            f'{html.escape(item.get("app") or "")} — {html.escape((item.get("title") or "")[:120])}</li>')
            if rows:
                parts.append("<details><summary>focus timeline</summary><ol>" + "".join(rows) + "</ol></details>")
            if segment["errors"]:
                parts.append(f'<p class="err">{html.escape("; ".join(segment["errors"]))}</p>')
        agent = step["agent_log"]
        if agent:
            calls = "".join(f'<li><b>{html.escape(str(c["tool"]))}</b> <code>{html.escape(c["arguments"][:300])}</code></li>'
                            for c in agent["tool_calls"][:400])
            parts.append(f'<details><summary>agent log: {agent["tool_call_count"]} tool calls '
                         f'{html.escape(json.dumps(agent["tool_calls_by_name"]))}, tokens {html.escape(json.dumps(agent["tokens"]))}'
                         f'</summary><ol>{calls}</ol></details>')
        gui = step["gui_helper"]
        if gui:
            parts.append(f'<p>gui.py helper: {gui["count"]} actions {html.escape(json.dumps(gui["by_action"]))}</p>')
        blocks.append('<section>' + "".join(parts) + '</section>')
    page = f"""<!doctype html><meta charset="utf-8"><title>{html.escape(trial_name)} trajectory</title>
<style>body{{font:14px system-ui,sans-serif;margin:24px;max-width:1360px}}video{{width:100%;max-width:1280px;background:#111}}
section{{border-top:1px solid #ccc;padding-top:8px;margin-top:20px}}code{{font-size:12px}}.err{{color:#b00}}small{{color:#555;font-weight:normal}}</style>
<h1>{html.escape(trial_name)}</h1><p>{html.escape(report["task_name"] or "")} · agent {html.escape(json.dumps(report["agent"]))} ·
final reward {html.escape(json.dumps(report["final_rewards"]))}. Video is the container's X11 desktop; input counts come from the X server
(any source). Recordings are observational and not tamper-proof.</p>
{"".join(blocks)}
<script>function seek(id,t){{const v=document.getElementById(id);if(v){{v.currentTime=t;v.play();}}}}</script>"""
    (out_dir / "index.html").write_text(page)


def trial_dirs(path):
    # Accepts `-o` dirs (jobs/<name>/<timestamp>/<trial>), job dirs and trial dirs.
    found = {result.parent for result in path.glob("**/result.json")
             if (result.parent / "steps").is_dir() and "trajectory" not in result.parent.parts}
    return sorted(found)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("path", type=Path, help="a Harbor job dir or one trial dir")
    args = parser.parse_args()
    trials = trial_dirs(args.path.resolve())
    if not trials:
        raise SystemExit("no multi-step trial (result.json + steps/) found")
    for trial in trials:
        result = load(trial / "result.json", {})
        report = {"schema": "cua-trajectory-report-v1", "trial": trial.name, "task_name": result.get("task_name"),
                  "agent": (result.get("agent_info") or {}), "final_rewards": (result.get("verifier_result") or {}).get("rewards"),
                  "steps": [step_report(trial, step) for step in result.get("step_results") or []]}
        out_dir = trial / "trajectory"
        out_dir.mkdir(exist_ok=True)
        (out_dir / "trajectory.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
        render(trial.name, report, out_dir)
        recorded = sum(1 for step in report["steps"] if step["desktop_recording"])
        print(f"{trial.name}: {recorded}/{len(report['steps'])} steps recorded -> {out_dir / 'index.html'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
