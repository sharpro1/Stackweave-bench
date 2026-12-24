#!/usr/bin/env python3
"""Export the finished CUA-StackWeave tasks as a self-contained Harbor pack for Kubernetes backends.

The source tasks in examples/harbor/tasks stay as they are. Each exported task differs from its source in:

- environment/Dockerfile builds the desktop from debian:bookworm-slim (runtime/Dockerfile.harbor, the
  stage cua-harbor-pack-v2 uses, plus the Playwright layer of runtime/Dockerfile.evolution) instead of
  the local cua-evolution:agent image; the task's docker-compose.yaml (build args only) is dropped.
- the entrypoint, started as root (Kubernetes runAsUser: 0), switches to the desktop user before it
  starts the desktop and the app; the step healthchecks (trajectory start) do the same through
  /usr/local/bin/cua-as-desktop; the verifier user is pinned to desktop.
- the build timeout covers the desktop stage, which is no longer prebuilt.

Instructions, reference solutions, verifiers, timeouts, resources and network policy are copied unchanged.
"""

import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import sys
import tarfile
import tempfile
import tomllib

from validate_stackweave_pack import tree_digest, validate_pack


ROOT = Path(__file__).resolve().parents[1]
SOURCE_TASKS = ROOT / "examples/harbor/tasks"
PACK_VERSION = "1.0.0"
TASKS = (
    "cua-evo-airtrail-001",
    "cua-evo-databasement-001",
    "cua-evo-karakeep-001",
    "cua-evo-openfrontio-001",
    "cua-evo-pocketid-001",
    "cua-evo-romm-001",
    "cua-evo-spliit-001",
    "cua-evo-tududi-001",
    "cua-evo-game2048-001",
    "cua-evo-healthchecks-001",
    "cua-evo-linkding-001",
)
NOT_INCLUDED = {
    "cua-evo-beszel-001": "控制校准 95/96（s2 有一次 oracle 失败），未运行 Harbor oracle/nop",
    "cua-evo-rauthy-001": "第二轮未完成：没有累积验证器、变异体和校准",
}
NOT_YET_VALIDATED = "本地 oracle/nop 运行验证尚未完成，通过后随下一版题包提供"
STACKS = {
    "cua-evo-airtrail-001": ("AirTrail", "SvelteKit、Bun、PostgreSQL"),
    "cua-evo-databasement-001": ("Databasement", "Laravel、PHP 8.5、SQLite、PostgreSQL"),
    "cua-evo-karakeep-001": ("Karakeep", "Next.js、pnpm、SQLite"),
    "cua-evo-openfrontio-001": ("OpenFrontIO", "TypeScript、Node 24"),
    "cua-evo-pocketid-001": ("Pocket ID", "Go、SvelteKit、SQLite"),
    "cua-evo-romm-001": ("RomM", "FastAPI、Vue、PostgreSQL、Redis"),
    "cua-evo-spliit-001": ("Spliit", "Next.js、Prisma、PostgreSQL"),
    "cua-evo-tududi-001": ("tududi", "Express、React、SQLite"),
    "cua-evo-game2048-001": ("2048", "原生 JS、Python API、SQLite"),
    "cua-evo-healthchecks-001": ("Healthchecks", "Django、SQLite"),
    "cua-evo-linkding-001": ("linkding", "Django、SQLite"),
}
README_TASKS_BEGIN = "<!-- tasks:begin -->"
README_TASKS_END = "<!-- tasks:end -->"
RUNTIME_FILES = (
    "fetch-vscode.sh", "vscode-package.sh", "server.py", "entrypoint.sh",
    "browser-entrypoint.sh", "demo.html", "gnome-entrypoint.sh", "gnome-session.sh",
    "coding-entrypoint.sh", "coding-session.sh", "codex-trial-entrypoint.sh",
    "agent_server.py", "recorder.py", "evolution-requirements.txt", "cua-as-desktop.sh",
)
SKIPPED_PARTS = {"__pycache__", ".DS_Store"}
# The desktop stage alone takes 10-15 minutes on a cold cache; keep at least this much build time.
MIN_BUILD_TIMEOUT_SEC = 3600.0
LOCAL_BASE = "ARG BASE_IMAGE=cua-evolution:agent\n"
EVOLUTION_STAGE = """\
# Playwright layer of runtime/Dockerfile.evolution: pinned Python packages that drive the system
# Chromium for the verifiers' browser checks (no Playwright browser download), and the helper that runs
# a command as the desktop user when a Kubernetes backend starts it as root.
FROM cua-desktop AS cua-evolution
USER root
COPY runtime/evolution-requirements.txt /opt/cua-evolution-requirements.txt
RUN python3 -m pip install --no-cache-dir --break-system-packages -r /opt/cua-evolution-requirements.txt
COPY runtime/cua-as-desktop.sh /usr/local/bin/cua-as-desktop
RUN chmod 755 /usr/local/bin/cua-as-desktop
ENV PLAYWRIGHT_SKIP_BROWSER_DOWNLOAD=1 CUA_RECORD=0
USER desktop
WORKDIR /home/desktop/workspace
"""
ENTRYPOINT_HEAD = "#!/bin/sh\nset -eu\n"
ENTRYPOINT_DROP = """\
# Kubernetes backends start the container as root whatever the image USER says. Run the desktop, the
# app and everything they create as the agent user (desktop), as under Docker.
if [ "$(id -u)" = 0 ] && [ -z "${CUA_ENTRYPOINT_DROPPED:-}" ]; then
    export CUA_ENTRYPOINT_DROPPED=1
    exec /usr/local/bin/cua-as-desktop /bin/sh /app/harbor-gui-entrypoint.sh "$@"
fi
"""
TRAJECTORY_START = 'command = "python3 /opt/cua/cua_trajectory.py start '


def portable_dockerfile(original, name):
    """Inline the desktop and Playwright stages in place of the local cua-evolution:agent base image."""
    lines = original.splitlines(keepends=True)
    first_from = next(i for i, line in enumerate(lines) if line.startswith("FROM "))
    head, rest = lines[:first_from], lines[first_from:]
    if head.count(LOCAL_BASE) != 1:
        raise ValueError(f"{name}: expected one {LOCAL_BASE.strip()!r} before the first FROM")
    head.remove(LOCAL_BASE)
    if rest.count("FROM ${BASE_IMAGE}\n") != 1:
        raise ValueError(f"{name}: expected exactly one 'FROM ${{BASE_IMAGE}}' line")
    rest[rest.index("FROM ${BASE_IMAGE}\n")] = "FROM cua-evolution\n"
    desktop = (ROOT / "runtime/Dockerfile.harbor").read_text()
    text = (
        "".join(head)
        + ("\n" if head else "")
        + desktop.rstrip("\n") + "\n\n"
        + EVOLUTION_STAGE + "\n"
        + "# Task stages (unchanged except that the task image starts FROM cua-evolution).\n"
        + "".join(rest)
    )
    if "BASE_IMAGE" in text or "cua-evolution:agent" in text:
        raise ValueError(f"{name}: local base image reference left in the Dockerfile")
    return text


def patch_entrypoint(text, name):
    if not text.startswith(ENTRYPOINT_HEAD):
        raise ValueError(f"{name}: harbor-gui-entrypoint.sh does not start with {ENTRYPOINT_HEAD!r}")
    return ENTRYPOINT_HEAD + ENTRYPOINT_DROP + text[len(ENTRYPOINT_HEAD):]


def patch_task_toml(text, name):
    config = tomllib.loads(text)
    steps = config.get("steps") or []
    if not steps:
        raise ValueError(f"{name}: no [[steps]]")
    if text.count(TRAJECTORY_START) != len(steps):
        raise ValueError(f"{name}: expected one trajectory-start healthcheck per step")
    text = text.replace(TRAJECTORY_START, 'command = "/usr/local/bin/cua-as-desktop python3 /opt/cua/cua_trajectory.py start ')
    if "user" in config.get("verifier", {}):
        raise ValueError(f"{name}: [verifier] already sets a user")
    if text.count("\n[verifier]\n") != 1:
        raise ValueError(f"{name}: expected one [verifier] table")
    text = text.replace(
        "\n[verifier]\n",
        "\n[verifier]\n"
        "# Kubernetes backends run the verifier as root unless a user is set; the verifiers start PostgreSQL\n"
        "# (which refuses root) and stop the entrypoint's app, so run them as desktop, as under Docker.\n"
        'user = "desktop"\n',
        1,
    )
    timeout = config["environment"].get("build_timeout_sec", 0.0)
    if timeout < MIN_BUILD_TIMEOUT_SEC:
        text, count = re.subn(r"(?m)^build_timeout_sec = [\d.]+$", f"build_timeout_sec = {MIN_BUILD_TIMEOUT_SEC}", text)
        if count != 1:
            raise ValueError(f"{name}: cannot raise build_timeout_sec")
    patched = tomllib.loads(text)
    assert patched["verifier"]["user"] == "desktop"
    assert all(s["healthcheck"]["command"].startswith("/usr/local/bin/cua-as-desktop ") for s in patched["steps"])
    return text


def patch_task_spec(spec):
    spec = dict(spec)
    environment = dict(spec.get("environment", {}))
    environment["base_image"] = "inline stages cua-desktop (debian:bookworm-slim) + cua-evolution"
    environment.pop("base_image_id", None)
    spec["environment"] = environment
    spec["platform_pack"] = {
        "pack": "cua-stackweave-pack", "version": PACK_VERSION,
        "changes": [
            "Dockerfile builds the desktop and Playwright stages from debian:bookworm-slim; no local base image, no Compose file",
            "entrypoint switches to the desktop user when started as root (Kubernetes runAsUser: 0)",
            "step healthchecks run through /usr/local/bin/cua-as-desktop",
            "[verifier] user = desktop",
            f"build_timeout_sec at least {MIN_BUILD_TIMEOUT_SEC:g}",
        ],
        "unchanged": "instructions, reference solutions, verifiers, agent/verifier timeouts, resources, network policy",
    }
    return spec


def task_readme(spec, config):
    stages = spec.get("stages", [])
    rows = []
    for index, stage in enumerate(stages, 1):
        title = stage.get("title") or stage["name"]
        refs = ", ".join(stage.get("upstream_refs", [])[:2]) or "-"
        rows.append(f"| S{index} | `{stage['name']}` | {title} | {refs} |")
    provenance = spec.get("source_provenance", {})
    environment = config["environment"]
    return (
        f"# {spec['task_id']}\n\n"
        f"多阶段 Harbor 题（{len(stages)} 个阶段），源任务版本 {spec.get('task_version')}。"
        f"领域：{spec.get('domain')}；场景：{spec.get('scenario')}；"
        f"上游项目：{provenance.get('repository', '-')}（基线提交 `{str(provenance.get('base_commit', '-'))[:12]}`）。\n\n"
        "| 阶段 | 目录 | 内容 | 上游来源 |\n| --- | --- | --- | --- |\n" + "\n".join(rows) + "\n\n"
        "每个阶段的题面在 `steps/<阶段>/instruction.md`。`steps/<阶段>/solution/` 和 `steps/<阶段>/tests/` "
        "由 Harbor 在对应阶段上传，不在初始环境中；评分在独立的验证容器里进行（`environment_mode = \"separate\"`），"
        "最终奖励取最后一个阶段（`multi_step_reward_strategy = \"final\"`）。\n\n"
        f"资源：{environment.get('cpus')} CPU、{environment.get('memory_mb')} MB 内存、"
        f"{environment.get('storage_mb')} MB 存储；运行时网络只放行 "
        f"{', '.join(environment.get('allowed_hosts', []))}；构建时限 {environment.get('build_timeout_sec'):g} 秒。"
        "首次构建需要联网。\n\n"
        "本目录与源任务的差异见 `task_spec.json` 的 `platform_pack` 字段和题包根目录 README。\n"
    )


def copy_task(source, destination):
    destination.mkdir(parents=True)
    for path in sorted(source.rglob("*")):
        relative = path.relative_to(source)
        top = relative.parts[0]
        if top not in {"environment", "steps", "task.toml", "task_spec.json"}:
            continue  # authoring/, evidence/ and the author README stay in the source repository
        if any(part in SKIPPED_PARTS for part in relative.parts) or path.suffix == ".pyc":
            continue
        if relative == Path("environment/docker-compose.yaml"):
            continue
        if path.is_symlink():
            raise ValueError(f"Refusing symlink in task inputs: {path}")
        if path.is_dir():
            # Empty directories matter (refs/ of the vendored bare git repositories, workspace data/).
            (destination / relative).mkdir(parents=True, exist_ok=True)
        elif path.is_file():
            target = destination / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, target)

    name = source.name
    environment = destination / "environment"
    runtime = environment / "runtime"
    runtime.mkdir()
    for file_name in RUNTIME_FILES:
        shutil.copy2(ROOT / "runtime" / file_name, runtime / file_name)
    dockerfile = environment / "Dockerfile"
    dockerfile.write_text(portable_dockerfile(dockerfile.read_text(), name))
    entrypoint = environment / "harbor-gui-entrypoint.sh"
    entrypoint.write_text(patch_entrypoint(entrypoint.read_text(), name))
    config_path = destination / "task.toml"
    config_path.write_text(patch_task_toml(config_path.read_text(), name))
    spec = patch_task_spec(json.loads((destination / "task_spec.json").read_text()))
    (destination / "task_spec.json").write_text(json.dumps(spec, ensure_ascii=False, indent=2) + "\n")
    (destination / "README.md").write_text(task_readme(spec, tomllib.loads(config_path.read_text())))


def pack_readme(template, tasks, not_included):
    """Fill the task table of docs/STACKWEAVE-PACK.md for the tasks this pack contains."""
    rows = []
    for name in tasks:
        config = tomllib.loads((SOURCE_TASKS / name / "task.toml").read_text())
        project, stack = STACKS[name]
        environment = config["environment"]
        rows.append(f"| `{name}` | {len(config['steps'])} | {project} | {stack} | "
                    f"{environment['cpus']} / {environment['memory_mb']} / {environment['storage_mb']} |")
    section = (
        f"本包收录 {len(tasks)} 道多阶段全栈题。每道题从一个真实开源项目的固定提交出发，按上游 PR/issue 的演化顺序"
        "给出 3–4 个阶段的需求；智能体在同一个桌面环境中依次完成各阶段，最终奖励取最后一个阶段的评分。\n\n"
        "| 任务目录 | 阶段数 | 上游项目 | 技术栈 | CPU / 内存 MB / 存储 MB |\n| --- | ---: | --- | --- | --- |\n"
        + "\n".join(rows) + "\n\n"
        "源工作区里的以下题目未收入本包：\n\n"
        + "\n".join(f"- `{name}`：{reason}" for name, reason in not_included.items()) + "\n"
    )
    head, begin, rest = template.partition(README_TASKS_BEGIN)
    _, end, tail = rest.partition(README_TASKS_END)
    if not begin or not end:
        raise ValueError("docs/STACKWEAVE-PACK.md lacks the task table markers")
    return head + section + "\n" + tail.lstrip("\n")


def write_checksums(root):
    lines = []
    for path in sorted(root.rglob("*")):
        if path.is_file() and path.name != "SHA256SUMS":
            lines.append(f"{hashlib.sha256(path.read_bytes()).hexdigest()}  {path.relative_to(root).as_posix()}\n")
    (root / "SHA256SUMS").write_text("".join(lines))


def archive_pack(root):
    archive = root.with_name(root.name + ".tar.gz")
    with tarfile.open(archive, "w:gz", format=tarfile.PAX_FORMAT) as tar:
        tar.add(root, arcname=root.name)
    archive.with_name(archive.name + ".sha256").write_text(
        f"{hashlib.sha256(archive.read_bytes()).hexdigest()}  {archive.name}\n"
    )
    return archive


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--output", type=Path, default=ROOT / "deliverables/cua-stackweave-pack-v1")
    parser.add_argument("--tasks", nargs="+", choices=TASKS, metavar="TASK",
                        help="export only these tasks (default: all of " + ", ".join(TASKS) + ")")
    parser.add_argument("--version", default=PACK_VERSION, help="pack version recorded in MANIFEST.json")
    parser.add_argument("--no-archive", action="store_true", help="skip the .tar.gz (for local checks)")
    parser.add_argument("--evidence", type=Path, help="runtime validation directory (README.md, validation.json, "
                        "per-run files) copied into the pack as evidence/, its README.md as VALIDATION.md")
    args = parser.parse_args()
    if sys.version_info < (3, 11):
        parser.error("Python 3.11+ is required")
    tasks = [name for name in TASKS if name in set(args.tasks or TASKS)]
    not_included = {name: NOT_YET_VALIDATED for name in TASKS if name not in tasks} | NOT_INCLUDED
    output = args.output.resolve()
    if output.exists():
        parser.error(f"Output exists; choose a new directory to preserve it: {output}")
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".stackweave-pack-", dir=output.parent) as temp:
        staging = Path(temp) / output.name
        staging.mkdir()
        for name in tasks:
            copy_task(SOURCE_TASKS / name, staging / "tasks" / name)
        tools = staging / "tools"
        tools.mkdir()
        shutil.copy2(ROOT / "scripts/validate_stackweave_pack.py", tools / "validate_stackweave_pack.py")
        shutil.copy2(ROOT / "examples/harbor/k8s-root-sim.compose.yaml", tools / "k8s-root-sim.compose.yaml")
        readme = pack_readme((ROOT / "docs/STACKWEAVE-PACK.md").read_text(), tasks, not_included)
        (staging / "README.md").write_text(readme.replace("cua-stackweave-pack-v1/", output.name + "/"))
        (staging / "MANIFEST.json").write_text(json.dumps({
            "pack": "cua-stackweave-pack", "version": args.version, "harbor_version": "0.24.0",
            "format": "multi-step Harbor tasks (schema 1.4), single-container Dockerfile, separate verifier",
            "tasks": tasks, "not_included": not_included,
            "source": "ab-eva-cua/examples/harbor/tasks (scripts/build_stackweave_pack.py)",
            "runtime_validation": "VALIDATION.md and evidence/" if args.evidence else "not run",
        }, ensure_ascii=False, indent=2) + "\n")
        validation = validate_pack(staging)
        if validation["errors"]:
            raise ValueError("Export validation failed:\n" + "\n".join(validation["errors"]))
        validation["pack"] = output.name
        runtime = {"status": "not_run", "trials": []}
        if args.evidence:
            evidence = args.evidence.resolve()
            runtime = json.loads((evidence / "validation.json").read_text())
            missing = sorted(set(tasks) - {run["task"] for run in runtime.get("runs", [])})
            if missing:
                raise ValueError(f"evidence has no runs for: {', '.join(missing)}")
            for run in runtime["runs"]:
                if run["task"] in tasks and run["task_tree_sha256"] != tree_digest(staging / "tasks" / run["task"]):
                    raise ValueError(f"{run['task']}: exported task differs from the copy the evidence was run on")
            shutil.copytree(evidence, staging / "evidence")
            shutil.copy2(evidence / "README.md", staging / "VALIDATION.md")
        else:
            (staging / "VALIDATION.md").write_text(
                "# 生成时验证状态\n\n"
                f"导出器的结构、Dockerfile 来源、构建上下文、权限适配和 Shell 语法检查已通过（{validation['ready_summary']} 题）。"
                "本次生成没有构建镜像，也没有运行 oracle/nop。\n"
            )
        (staging / "validation.json").write_text(json.dumps({
            "static_validation": validation,
            "runtime_validation": runtime,
        }, ensure_ascii=False, indent=2) + "\n")
        write_checksums(staging)
        shutil.move(str(staging), output)
    print(f"Exported {len(tasks)} tasks to {output}")
    if not args.no_archive:
        print(f"Archive: {archive_pack(output)}")


if __name__ == "__main__":
    main()
