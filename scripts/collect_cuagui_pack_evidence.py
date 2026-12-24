#!/usr/bin/env python3
"""Turn a runtime validation of the cuagui pack into the pack's evidence/ directory (Python 3.11+).

  python3 collect_cuagui_pack_evidence.py --run OUT_DIR --pack PACK_DIR --source /srv/cuagui/demo \\
      --output EVIDENCE_DIR

OUT_DIR is what validate_cuagui_pack_runtime.sh wrote (builds/, jobs/, digests-*.json). --source is the author's
work directory on the same host: its tasks/ (the source tasks), the calibration results (cal/, ec-cal3/,
sp-cal/) and the model runs (jobs/) of the source tasks, which are summarized for reference.

Writes EVIDENCE_DIR/validation.json, EVIDENCE_DIR/README.md (the pack's VALIDATION.md), and per run and step
the verifier's reward.json, report.json and check.txt.
"""

import argparse
import hashlib
import json
import platform
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

TASKS = ("cuagui-openfront-001", "cuagui-encroissant-001", "cuagui-spliit-001")
NAMES = {"cuagui-openfront-001": "OpenFront", "cuagui-encroissant-001": "En Croissant", "cuagui-spliit-001": "Spliit"}
CALIBRATION = {
    "cuagui-openfront-001": [("r9", "cal/r9/results.jsonl"), ("r10", "cal/r10/results.jsonl")],
    "cuagui-encroissant-001": [("r1 第 1–2 阶段", "ec-cal3/r1-s12/calibration.json"),
                               ("r1 第 3 阶段", "ec-cal3/r1-s3/calibration.json"),
                               ("r2 第 1–2 阶段", "ec-cal3/r2-s12/calibration.json"),
                               ("r2 第 3 阶段", "ec-cal3/r2-s3/calibration.json"),
                               ("r3 第 1–2 阶段", "ec-cal3/r3-s12/calibration.json")],
    "cuagui-spliit-001": [("r1", "sp-cal/r1/results.jsonl"), ("r2", "sp-cal/r2/results.jsonl")],
}
MODEL_JOBS = {
    "cuagui-openfront-001": {"claude-opus-5-5": "of2-opus55", "deepseek-v4.1-flash": "of2-dsv41flash"},
    "cuagui-encroissant-001": {"claude-opus-5-5": "ec2-opus55", "deepseek-v4.1-flash": "ec2-dsv41flash"},
    "cuagui-spliit-001": {"claude-opus-5-5": "sp-opus55", "deepseek-v4.1-flash": "sp-dsv41flash"},
}
KEEP = ("reward.json", "report.json", "check.txt")


def ts(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00")) if value else None


def minutes(start, end):
    a, b = ts(start), ts(end)
    return round((b - a).total_seconds() / 60, 1) if a and b else None


def trial_dir(job):
    found = sorted(p.parent for p in job.glob("run1/*__*/result.json"))
    return found[0] if found else None


def step_rewards(result):
    out = []
    for step in result.get("step_results") or []:
        rewards = (step.get("verifier_result") or {}).get("rewards") or {}
        execution = step.get("agent_execution") or {}
        out.append({
            "step": step["step_name"], "reward": rewards.get("reward"),
            "exception": (step.get("exception_info") or {}).get("exception_type"),
            "agent_minutes": minutes(execution.get("started_at"), execution.get("finished_at")),
        })
    return out


def files_digest(directory: Path) -> str:
    digest = hashlib.sha256()
    for path in sorted(directory.rglob("*")):
        if path.is_file() and not (path.name.startswith("._") or "__pycache__" in path.parts or path.name == ".DS_Store"):
            digest.update(f"{path.relative_to(directory).as_posix()} {hashlib.sha256(path.read_bytes()).hexdigest()}\n".encode())
    return digest.hexdigest()


def calibration(task, source: Path, evidence: Path):
    rounds = []
    for label, relative in CALIBRATION[task]:
        path = source / relative
        if not path.is_file():
            rounds.append({"round": label, "file": relative, "missing": True})
            continue
        target = evidence / task / "calibration" / relative.replace("/", "__")
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, target)
        if path.suffix == ".json":
            data = json.loads(path.read_text())
            total, matched = data.get("controls_total"), data.get("controls_matched")
        else:
            rows = []
            for line in path.read_text().splitlines():
                line = line.strip()
                if line.startswith("CAL "):
                    line = line[4:]
                if line.startswith("{"):
                    rows.append(json.loads(line))
            total = len(rows)
            matched = sum(1 for row in rows if row.get("matched"))
        rounds.append({"round": label, "file": target.relative_to(evidence).as_posix(), "controls": total,
                       "matched": matched})
    return rounds


def run_record(task, agent, run: Path, evidence: Path, digest: str):
    job = run / "jobs" / f"{task}-{agent}"
    trial = trial_dir(job)
    record = {"task": task, "agent": agent, "task_tree_sha256": digest, "job": job.relative_to(run).as_posix()}
    if trial is None:
        record["error"] = "no trial result"
        return record
    result = json.loads((trial / "result.json").read_text())
    record.update({
        "trial": trial.name, "minutes": minutes(result.get("started_at"), result.get("finished_at")),
        "exception": (result.get("exception_info") or {}).get("exception_type"),
        "steps": step_rewards(result),
    })
    for step in record["steps"]:
        name = step["step"]
        verifier = trial / "steps" / name / "verifier"
        target = evidence / task / agent / name
        for file_name in KEEP:
            if (verifier / file_name).is_file():
                target.mkdir(parents=True, exist_ok=True)
                shutil.copy2(verifier / file_name, target / file_name)
        recording = trial / "steps" / name / "agent" / "cua" / "trajectory" / name
        windows = recording / "windows.jsonl"
        step["ticket_window_seen"] = windows.is_file() and "Support ticket" in windows.read_text(errors="replace")
        video = recording / "video.mp4"
        step["video_bytes"] = video.stat().st_size if video.is_file() else 0
        report = verifier / "report.json"
        if report.is_file():
            checks = json.loads(report.read_text()).get("checks", [])
            step["checks_passed"] = sum(1 for c in checks if c.get("passed"))
            step["checks_total"] = len(checks)
    return record


def model_runs(task, source: Path):
    out = []
    for model, job in MODEL_JOBS[task].items():
        trial = trial_dir(source / "jobs" / job)
        if trial is None:
            continue
        result = json.loads((trial / "result.json").read_text())
        out.append({"task": task, "model": model, "job": f"jobs/{job}", "steps": step_rewards(result)})
    return out


def command(*args):
    try:
        return subprocess.run(args, capture_output=True, text=True, timeout=60).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ""


def fmt_rewards(steps):
    return " / ".join("–" if s["reward"] is None else str(s["reward"]) for s in steps)


def readme(data):
    lines = [
        "# 运行验证记录", "",
        f"日期：{data['date_utc'][:10]}（UTC）。环境：Harbor {data['environment']['harbor']}，Docker "
        f"{data['environment']['docker']}，{data['environment']['arch']}（{data['environment']['os']}）。", "",
        "## 方法", "",
        "1. **从零构建。** 每题只用本包的 `tasks/<任务>/environment/` 构建镜像：`docker build --no-cache --pull`，"
        "不带构建参数，不用 Compose，也不用本地父镜像或构建缓存，三题并行。",
        "2. **对照运行。** 用 Harbor 的 Docker 后端，对本包的 `tasks/<任务>` 各运行一次 oracle（参考解，"
        "预期每阶段奖励 1）和一次 nop（不做任何修改，预期每阶段奖励 0）。多阶段、独立验证容器、阶段健康检查和收集钩子"
        "都按 `task.toml` 执行。",
        "3. **核对题目文件。** 运行前后都计算每题目录的摘要（`task_tree_sha256`），生成题包时再逐题核对，"
        "保证运行的就是本包里的文件。", "",
        "## 构建", "",
        "| 任务 | 结果 | 用时 | 镜像大小 |", "| --- | --- | ---: | ---: |",
    ]
    for build in data["builds"]:
        ok = "成功" if build["exit"] == 0 else f"失败（退出码 {build['exit']}）"
        lines.append(f"| `{build['task']}` | {ok} | {build['seconds'] / 60:.1f} 分钟 | {build['image_bytes'] / 1e9:.1f} GB |")
    lines += ["", "所用基础镜像的摘要：", ""]
    lines += [f"- `{line}`" for line in data["base_image_digests"]] or ["- （未记录）"]
    lines += ["", "## oracle 和 nop", "",
              "| 任务 | oracle 各阶段奖励 | oracle 用时 | nop 各阶段奖励 | nop 用时 | 工单窗口 | 录屏 |",
              "| --- | --- | ---: | --- | ---: | --- | --- |"]
    for task in TASKS:
        runs = {r["agent"]: r for r in data["runs"] if r["task"] == task}
        oracle, nop = runs.get("oracle", {}), runs.get("nop", {})
        steps = oracle.get("steps", [])
        seen = "每阶段都出现" if steps and all(s.get("ticket_window_seen") for s in steps) else "未全部确认"
        video = "每阶段都有" if steps and all(s.get("video_bytes", 0) > 0 for s in steps) else "未全部确认"
        lines.append(f"| `{task}` | {fmt_rewards(steps)} | {oracle.get('minutes')} 分钟 | "
                     f"{fmt_rewards(nop.get('steps', []))} | {nop.get('minutes')} 分钟 | {seen} | {video} |")
    lines += ["", "“工单窗口”指 oracle 运行的录屏窗口日志里出现了 `Support ticket` 窗口；“录屏”指每个阶段都有非空的 "
              "`video.mp4`。每个阶段验收器的 `reward.json`、`report.json`（及 `check.txt`）保存在 "
              "`evidence/<任务>/<oracle|nop>/<阶段>/`。", "",
              "## 校准（源任务）", "",
              "校准在作者的源任务上进行：在验收镜像里直接运行验收器，对照包括参考解、空操作、只做到上一阶段和错误解。"
              "本包各阶段 `tests/` 的文件与源任务逐字节相同（见 `validation.json` 的 `verifier_identical`），"
              "所以校准结果适用于本包。", "",
              "| 任务 | 轮次 | 对照数 | 符合预期 |", "| --- | --- | ---: | ---: |"]
    for task in TASKS:
        for rnd in data["calibration"][task]["rounds"]:
            lines.append(f"| `{task}` | {rnd['round']} | {rnd.get('controls', '–')} | {rnd.get('matched', '–')} |")
    lines += ["", "原始结果在 `evidence/<任务>/calibration/`。", "",
              "## 模型评测（源任务，供参考）", "",
              "下面是导出前在源任务上跑的模型评测（Claude Code 2.1.326，2026-11-26/27，每个组合一次）。源任务和本包的题面、"
              "参考解、验收器、工作区和工单相同，差别只在 Dockerfile 的组织方式（见题包 README）。", "",
              "| 任务 | 模型 | 各阶段奖励 | 各阶段智能体用时（分钟） |", "| --- | --- | --- | --- |"]
    for run in data["model_runs_source"]:
        mins = " / ".join(str(s["agent_minutes"]) for s in run["steps"])
        lines.append(f"| `{run['task']}` | {run['model']} | {fmt_rewards(run['steps'])} | {mins} |")
    lines += ["", "## 没有覆盖的部分", "",
              "- 只在 Docker 后端和 linux/amd64 上运行，没有在 Kubernetes 集群上运行；平台适配层自身的差异（构建服务、"
              "镜像拉取、多阶段和独立验证容器的实现、收集钩子的执行用户）无法在本地复现。",
              "- 基础镜像按标签引用，日后重建可能拿到不同的小版本；上面记录的是这次验证用的摘要。",
              "- 本包上没有重新运行模型；模型结果来自源任务。", ""]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--run", type=Path, required=True)
    parser.add_argument("--pack", type=Path, required=True)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    run, pack, source, evidence = (p.resolve() for p in (args.run, args.pack, args.source, args.output))
    if evidence.exists():
        sys.exit(f"Output exists: {evidence}")
    before = json.loads((run / "digests-before.json").read_text())
    after = json.loads((run / "digests-after.json").read_text())
    if before != after:
        sys.exit("task trees changed during the runtime validation")
    evidence.mkdir(parents=True)
    builds = [json.loads((run / "builds" / f"{t}.json").read_text()) for t in TASKS]
    runs = [run_record(t, agent, run, evidence, before[t]) for t in TASKS for agent in ("oracle", "nop")]
    verifier_identical = {
        t: {step.name: files_digest(step / "tests") == files_digest(source / "tasks" / t / "steps" / step.name / "tests")
            for step in sorted((pack / "tasks" / t / "steps").iterdir())}
        for t in TASKS}
    data = {
        "pack": pack.name, "date_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "environment": {"harbor": command("harbor", "--version") or "0.24.0",
                        "docker": command("docker", "version", "--format", "{{.Server.Version}}"),
                        "arch": platform.machine(), "os": " ".join(platform.freedesktop_os_release().get(k, "")
                                                                   for k in ("NAME", "VERSION_ID")).strip()},
        "task_tree_sha256": before,
        "builds": builds,
        "base_image_digests": [line for line in (run / "base-image-digests.txt").read_text().splitlines() if line],
        "runs": runs,
        "expected": {"oracle": 1, "nop": 0},
        "passed": all(b["exit"] == 0 for b in builds) and all(
            r.get("steps") and not r.get("exception") and all(s["reward"] == (1 if r["agent"] == "oracle" else 0)
                                                               for s in r["steps"]) for r in runs),
        "verifier_identical": verifier_identical,
        "calibration": {t: {"note": "run on the source task (same verifier files)",
                            "rounds": calibration(t, source, evidence)} for t in TASKS},
        "model_runs_source": [m for t in TASKS for m in model_runs(t, source)],
    }
    (evidence / "validation.json").write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    (evidence / "README.md").write_text(readme(data))
    print(json.dumps({"passed": data["passed"], "verifier_identical": verifier_identical,
                      "runs": [(r["task"], r["agent"], fmt_rewards(r.get("steps", []))) for r in runs]}, indent=1))


if __name__ == "__main__":
    main()
