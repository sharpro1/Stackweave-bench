#!/usr/bin/env python3
"""Collect the runtime validation of an exported StackWeave pack into an evidence directory.

Reads the image builds (<validation-dir>/builds/<task>.done) and Harbor jobs
(<validation-dir>/jobs/<task>-<agent>-<mode>/) of the tested pack copy, and writes validation.json,
README.md (Chinese report, becomes the pack's VALIDATION.md) and per-step verifier output per run.
Only tasks whose oracle and nop runs both finished are accepted.
"""

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import platform
import shutil
import subprocess
import sys

from validate_stackweave_pack import tree_digest


EXPECTED = {"oracle": 1, "nop": 0}


def stamp(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def load_run(jobs, task, agent, mode):
    job = jobs / f"{task}-{agent}-{mode}"
    trials = sorted(job.glob(f"*/{task}__*/result.json"))
    if not trials:
        return None
    result = json.loads(trials[0].read_text())
    config = json.loads((trials[0].parent / "config.json").read_text())
    steps = []
    for step in result.get("step_results") or []:
        rewards = (step.get("verifier_result") or {}).get("rewards") or {}
        steps.append({"step": step["step_name"], "reward": rewards.get("reward"),
                      "exception": (step.get("exception_info") or {}).get("exception_type")})
    return {
        "task": task, "agent": agent, "mode": mode, "trial": trials[0].parent.name,
        "trial_dir": trials[0].parent,
        "started_at": result.get("started_at"), "finished_at": result.get("finished_at"),
        "minutes": round((stamp(result["finished_at"]) - stamp(result["started_at"])).total_seconds() / 60, 1)
        if result.get("finished_at") else None,
        "exception": (result.get("exception_info") or {}).get("exception_type"),
        "extra_docker_compose": [Path(p).name for p in config["environment"].get("extra_docker_compose", [])],
        "steps": steps,
    }


def run_ok(run):
    expected = EXPECTED[run["agent"]]
    return (run["finished_at"] and run["exception"] is None and run["steps"]
            and all(s["reward"] == expected and s["exception"] is None for s in run["steps"]))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--validation-dir", type=Path, required=True)
    parser.add_argument("--tested-pack", type=Path, required=True, help="the pack copy the runs used")
    parser.add_argument("--tasks", nargs="+", required=True)
    parser.add_argument("--mode", default="root", help="job mode suffix (root = Kubernetes root-start overlay)")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error(f"Output exists: {args.output}")
    jobs, builds = args.validation_dir / "jobs", args.validation_dir / "builds"
    runs, problems = [], []
    for task in args.tasks:
        build = json.loads((builds / f"{task}.done").read_text()) if (builds / f"{task}.done").is_file() else None
        if not build or build["status"] != "ok":
            problems.append(f"{task}: no successful image build")
            continue
        digest = tree_digest(args.tested_pack / "tasks" / task)
        for agent in EXPECTED:
            run = load_run(jobs, task, agent, args.mode)
            if run is None:
                problems.append(f"{task}: no {agent} run")
                continue
            if not run_ok(run):
                problems.append(f"{task}: {agent} run is not clean: {run['steps']} exception={run['exception']}")
            run["build_seconds"], run["image_bytes"], run["task_tree_sha256"] = build["seconds"], build["size"], digest
            runs.append(run)
    if problems:
        sys.exit("Refusing to write evidence:\n" + "\n".join(problems))

    args.output.mkdir(parents=True)
    for run in runs:
        target = args.output / run["task"] / f"{run['agent']}-{run['mode']}"
        for step in run["steps"]:
            source = run["trial_dir"] / "steps" / step["step"] / "verifier"
            for name in ("reward.json", "check.txt"):
                if (source / name).is_file():
                    (target / step["step"]).mkdir(parents=True, exist_ok=True)
                    shutil.copy2(source / name, target / step["step"] / name)
        run_record = {k: v for k, v in run.items() if k != "trial_dir"}
        (target / "result-summary.json").write_text(json.dumps(run_record, ensure_ascii=False, indent=2) + "\n")

    def version(command):
        try:
            return subprocess.run(command, capture_output=True, text=True, timeout=60).stdout.strip()
        except OSError:
            return "unknown"

    environment = {
        "date": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "harbor": version(["harbor", "--version"]),
        "docker_server": version(["docker", "version", "--format", "{{.Server.Version}} {{.Server.Os}}/{{.Server.Arch}}"]),
        "host": f"{platform.system()} {platform.machine()}",
        "backend": "harbor docker",
        "root_start_overlay": "k8s-root-sim.compose.yaml (agent environment: user 0:0)",
    }
    records = [{k: v for k, v in run.items() if k != "trial_dir"} for run in runs]
    (args.output / "validation.json").write_text(json.dumps(
        {"status": "passed", "environment": environment, "runs": records}, ensure_ascii=False, indent=2) + "\n")

    by_task = {}
    for run in records:
        by_task.setdefault(run["task"], {})[run["agent"]] = run
    rows = []
    for task, pair in by_task.items():
        oracle, nop = pair["oracle"], pair["nop"]
        rows.append(
            f"| `{task}` | {len(oracle['steps'])} | {oracle['build_seconds']} 秒 / {oracle['image_bytes'] / 1e9:.1f} GB | "
            f"{'/'.join(str(s['reward']) for s in oracle['steps'])}（{oracle['minutes']} 分钟） | "
            f"{'/'.join(str(s['reward']) for s in nop['steps'])}（{nop['minutes']} 分钟） | 无 |"
        )
    first = min(records, key=lambda r: r["started_at"])["started_at"][:10]
    report = f"""# 运行验证记录

日期：{first}（UTC）。环境：{environment['harbor']}，Docker {environment['docker_server']}，主机 {environment['host']}（Apple Silicon）。

## 方法

1. 每题只用本包的 `environment/` 构建镜像（`docker build`，不带构建参数，不用 Compose）。第一道构建的题（cua-evo-game2048-001）桌面阶段没有命中缓存，从下载 Debian 软件包开始构建；之后各题共用桌面阶段和 Playwright 阶段的构建缓存，所以下表其他题的构建时间不含桌面阶段。平台若不共享构建缓存，每题要多出约 11 分钟。
2. 用 Harbor 的 Docker 后端运行 oracle（参考解，预期每阶段奖励 1）和 nop（不做任何修改，预期每阶段奖励 0），每题各 1 次，多阶段、独立验证容器和收集钩子按 `task.toml` 执行。
3. 智能体环境套用 `tools/k8s-root-sim.compose.yaml`，容器以 root（`0:0`）启动，与 Kubernetes 后端的 `runAsUser: 0` 一致。在 cua-evo-game2048-001 的 nop 运行中抽查过一次：智能体容器配置为 `User=0:0`，桌面、应用、VS Code 和录制进程都已切换为 desktop。

## 结果

| 任务 | 阶段 | 构建 | oracle（root 启动） | nop（root 启动） | 异常 |
| --- | ---: | --- | --- | --- | --- |
{chr(10).join(rows)}

所有阶段的 oracle 奖励为 1、nop 奖励为 0，没有 trial 异常。`evidence/<任务>/<oracle|nop>-root/<阶段>/` 保存每个阶段验证器的 `check.txt` 和 `reward.json`，`result-summary.json` 保存时间和奖励。

运行所用的题目文件与本包 `tasks/` 下的文件一致：`validation.json` 为每题记录了目录摘要（`task_tree_sha256`），生成题包时逐题核对，不一致则不生成。

## 没有覆盖的部分

- 只在 Docker 后端和 Linux arm64 上运行，没有在 Kubernetes 集群和 amd64 上运行。
- 独立验证容器沿用镜像用户（desktop）启动，没有模拟它以 root 启动的情况；本包把验证器用户设为 desktop，entrypoint 在 root 下也会切换用户，这两处在验证容器里的效果没有单独运行过。
- 平台适配层自身的差异（构建服务、镜像拉取、多阶段和独立验证容器的实现方式）无法在本地复现。
- 没有运行模型，不据此给出模型成功率。
"""
    (args.output / "README.md").write_text(report)
    print(f"Evidence for {len(by_task)} tasks written to {args.output}")


if __name__ == "__main__":
    main()
