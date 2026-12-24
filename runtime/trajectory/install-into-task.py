#!/usr/bin/env python3
"""Wire per-step trajectory recording into a multi-step Harbor task (idempotent).

  python3 runtime/trajectory/install-into-task.py examples/harbor/tasks/<task>     # apply
  python3 runtime/trajectory/install-into-task.py --check examples/harbor/tasks/<task>

Changes to the task:
  environment/cua_trajectory.py      copy of runtime/trajectory/cua_trajectory.py
  environment/Dockerfile             COPY it to /opt/cua/cua_trajectory.py
  task.toml, every [[steps]]         [steps.healthcheck]: `cua_trajectory start --step <name>`
                                     (runs after setup, before the agent, always exits 0)
                                     [[steps.verifier.collect]]: `cua_trajectory stop` (runs after
                                     the agent, before artifact collection and log archiving)
The recording lands in Harbor's trial dir as steps/<step>/agent/cua/trajectory/<step>/.
"""

import argparse
import hashlib
import re
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
RECORDER = HERE / "cua_trajectory.py"
MARK = "# cua-trajectory (installed by runtime/trajectory/install-into-task.py)"
COPY_LINE = "COPY --chown=desktop:desktop cua_trajectory.py /opt/cua/cua_trajectory.py"


def step_blocks(text, name):
    return (f'{MARK}\n[steps.healthcheck]\n'
            f'command = "python3 /opt/cua/cua_trajectory.py start --step {name} --prune-finalized >/dev/null 2>&1; true"\n'
            f'timeout_sec = 120.0\nretries = 0\nstart_period_sec = 0.0\n\n'
            f'[[steps.verifier.collect]]\n'
            f'command = "python3 /opt/cua/cua_trajectory.py stop"\nuser = "desktop"\ntimeout_sec = 300.0\n')


def patch_toml(text):
    if MARK in text:
        return text, False
    parts = re.split(r'(?m)^(?=\[\[steps\]\]\s*$)', text)
    head, steps = parts[0], parts[1:]
    if not steps:
        raise SystemExit("task.toml has no [[steps]]")
    out = [head]
    for block in steps:
        match = re.search(r'(?m)^name\s*=\s*"([^"]+)"', block)
        if not match:
            raise SystemExit("a [[steps]] block has no name")
        if re.search(r'(?m)^\[steps\.healthcheck\]|^\[\[steps\.verifier\.collect\]\]', block):
            raise SystemExit(f"step {match.group(1)} already defines a healthcheck/collect; merge by hand")
        out.append(block.rstrip("\n") + "\n\n" + step_blocks(text, match.group(1)) + "\n")
    return "".join(out).rstrip("\n") + "\n", True


def patch_dockerfile(text):
    if COPY_LINE in text:
        return text, False
    lines = text.splitlines()
    anchor = max((i for i, line in enumerate(lines) if line.startswith("COPY")), default=None)
    if anchor is None:
        raise SystemExit("Dockerfile has no COPY line to anchor on")
    lines.insert(anchor + 1, COPY_LINE)
    return "\n".join(lines) + "\n", True


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("task", type=Path)
    parser.add_argument("--check", action="store_true", help="report state, change nothing")
    args = parser.parse_args()
    task = args.task.resolve()
    toml_path, docker_path = task / "task.toml", task / "environment" / "Dockerfile"
    copy_path = task / "environment" / "cua_trajectory.py"
    for path in (toml_path, docker_path):
        if not path.is_file():
            raise SystemExit(f"missing {path}")
    toml_new, toml_changed = patch_toml(toml_path.read_text())
    docker_new, docker_changed = patch_dockerfile(docker_path.read_text())
    want = hashlib.sha256(RECORDER.read_bytes()).hexdigest()
    have = hashlib.sha256(copy_path.read_bytes()).hexdigest() if copy_path.is_file() else None
    state = {"task": task.name, "task_toml": "patch" if toml_changed else "ok",
             "dockerfile": "patch" if docker_changed else "ok",
             "recorder_copy": "ok" if have == want else ("update" if have else "add")}
    if args.check:
        print(state)
        return 0 if set(state.values()) <= {"ok", task.name} else 1
    if toml_changed:
        toml_path.write_text(toml_new)
    if docker_changed:
        docker_path.write_text(docker_new)
    if have != want:
        shutil.copyfile(RECORDER, copy_path)
    print(state)
    return 0


if __name__ == "__main__":
    sys.exit(main())
