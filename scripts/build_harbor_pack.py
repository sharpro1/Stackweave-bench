#!/usr/bin/env python3
"""Export the three v1 tasks as portable, single-container Harbor tasks.

Only task inputs and explicitly selected runtime assets are exported. Upstream
CUA-SWE material remains an explicit, checksum-verified import as in v1.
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

from validate_harbor_pack import validate_pack


ROOT = Path(__file__).resolve().parents[1]
TASKS = (
    "cua-code-fix-tests",
    "cua-fullstack-taskboard",
    "cuaswe-2048-seeded-restart-parity",
)
RUNTIME_FILES = (
    "fetch-vscode.sh", "vscode-package.sh", "server.py", "entrypoint.sh",
    "browser-entrypoint.sh", "demo.html", "gnome-entrypoint.sh", "gnome-session.sh",
    "coding-entrypoint.sh", "coding-session.sh", "codex-trial-entrypoint.sh",
    "agent_server.py", "recorder.py",
)
EXCLUDED = {
    "environment/docker-compose.yaml", "environment/game", "environment/private",
    "tests/verifier", "tests/negative.patch", "solution/gold.patch",
}


def copy_task(source, destination):
    destination.mkdir(parents=True)
    for name in ("task.toml", "instruction.md", "permissions.json", "task_spec.json"):
        path = source / name
        if name == "instruction.md" and source.name.startswith("cuaswe-"):
            continue
        if path.is_file():
            shutil.copy2(path, destination / name)
    for name in ("environment", "tests", "solution"):
        for path in sorted((source / name).rglob("*")):
            relative = path.relative_to(source)
            if any(part in (".git", "__pycache__", ".DS_Store") for part in relative.parts):
                continue
            if path.suffix == ".pyc" or any(relative == Path(p) or Path(p) in relative.parents for p in EXCLUDED):
                continue
            if path.is_symlink():
                raise ValueError(f"Refusing symlink in task inputs: {path}")
            if path.is_file():
                target = destination / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(path, target)

    environment = destination / "environment"
    runtime = environment / "runtime"
    runtime.mkdir()
    for name in RUNTIME_FILES:
        shutil.copy2(ROOT / "runtime" / name, runtime / name)
    original = (environment / "Dockerfile").read_text()
    prefix = "ARG BASE_IMAGE=cua-handoff:agent\nFROM ${BASE_IMAGE}\n"
    if not original.startswith(prefix):
        raise ValueError(f"Unexpected task Dockerfile base: {source.name}")
    portable = (ROOT / "runtime/Dockerfile.harbor").read_text()
    (environment / "Dockerfile").write_text(
        portable + "\n# Task-specific environment.\nFROM cua-desktop\n" + original.removeprefix(prefix)
    )
    (environment / ".dockerignore").write_text(
        ".git\n**/__pycache__\n**/*.pyc\n**/.DS_Store\n.env*\n**/.env*\n"
    )
    config = (destination / "task.toml").read_text().replace('version = "1.0"', 'schema_version = "1.4"', 1)
    config = re.sub(r"build_timeout_sec = [\d.]+", "build_timeout_sec = 2400.0", config)
    (destination / "task.toml").write_text(config)
    (destination / "README.md").write_text(
        f"# {source.name}\n\n"
        "本目录是一道单容器 Harbor 题。`instruction.md` 是智能体题面，"
        "`solution/` 和 `tests/` 由 Harbor 在对应阶段上传，未复制到初始环境。\n\n"
        "构建上下文为 `environment/`，Dockerfile 包含桌面依赖，无需预先构建本地父镜像。"
        "首次构建需要联网，具体运行和导入命令见 ../../README.md。\n\n"
        + ("此题的上游题面、游戏、参考补丁和评分器需先显式导入，未导入不能评测。\n\n"
           if source.name.startswith("cuaswe-") else "")
        + '从本目录运行单题：`harbor run -p . -a oracle -n 1 -k 1 -o "$PWD/../../jobs/oracle" --delete -y`。\n'
    )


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
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "deliverables/cua-harbor-pack-v2")
    args = parser.parse_args()
    if sys.version_info < (3, 11):
        parser.error("Python 3.11+ is required; use uv run --python 3.11 python scripts/build_harbor_pack.py")
    output = args.output.resolve()
    if output.exists():
        parser.error(f"Output exists; choose a new directory to preserve it: {output}")
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".harbor-pack-", dir=output.parent) as temp:
        staging = Path(temp) / output.name
        staging.mkdir()
        for name in TASKS:
            copy_task(ROOT / "examples/harbor/tasks" / name, staging / "tasks" / name)
        (staging / "tools").mkdir()
        shutil.copy2(ROOT / "examples/harbor/scripts/import_cuaswe.py", staging / "tools/import_cuaswe.py")
        shutil.copy2(ROOT / "scripts/validate_harbor_pack.py", staging / "tools/validate_harbor_pack.py")
        shutil.copy2(ROOT / "docs/HARBOR-PACK.md", staging / "README.md")
        (staging / "MANIFEST.json").write_text(json.dumps({
            "pack": "cua-harbor-pack", "version": "2.0.0", "harbor_version": "0.24.0",
            "format": "single-container Dockerfile", "tasks": list(TASKS),
            "requires_import": [TASKS[-1]], "scoring_baseline": "cua-harbor-pack-v1",
            "runtime_validation": "See VALIDATION.md if present; no run claimed by exporter.",
        }, indent=2) + "\n")
        validation = validate_pack(staging, allow_unimported=True)
        if validation["errors"]:
            raise ValueError("Export validation failed:\n" + "\n".join(validation["errors"]))
        validation["pack"] = output.name
        (staging / "validation.json").write_text(json.dumps({
            "static_validation": validation,
            "runtime_validation": {"status": "not_run", "trials": []},
        }, ensure_ascii=False, indent=2) + "\n")
        (staging / "VALIDATION.md").write_text(
            "# 生成时验证状态\n\n"
            "导出器的结构、构建上下文、Shell 语法和文件检查已通过。"
            "2048 尚未导入，上游材料缺失已明确标记，因此当前就绪任务为 2/3。\n\n"
            "本次生成尚未执行 Docker 构建或 oracle/nop，也未调用 Harbor 原生解析器。"
            "请按 README 完成导入、`--harbor` 校验和运行对照，再更新验证报告。"
            "旧包的运行结果不会自动作为此包的验证结果。\n"
        )
        write_checksums(staging)
        shutil.move(str(staging), output)
    archive = archive_pack(output)
    print(f"Exported {len(TASKS)} task directories to {output}")
    print("2048 requires the pinned upstream import before full evaluation.")
    print(f"Archive: {archive}")


if __name__ == "__main__":
    main()
