#!/usr/bin/env python3
"""Export the strong-GUI demo tasks as a self-contained Harbor pack (cuagui-pack), Python 3.11+.

Runs where the full task trees are (the remote host; environment/workspace/ holds the exported upstream code):

  python3 build_cuagui_pack.py export --source /srv/cuagui/demo/tasks --base /srv/cuagui/demo/base \\
      --docs docs/cuagui-pack --output /srv/cuagui/demo/deliverables/cuagui-pack-v1
  # build the images and run oracle/nop on the exported tasks, collect the evidence (pack-validation/), then
  python3 build_cuagui_pack.py finalize /srv/cuagui/demo/deliverables/cuagui-pack-v1 --evidence EVIDENCE_DIR

Each exported task is a closure: its environment/ directory is the whole build context. The differences from
the source task:

- environment/Dockerfile starts with the shared desktop as the inline stage cua-desktop-base (built from
  debian:bookworm-slim with the files copied to environment/cua-base/) in place of the local image
  cuagui/desktop-base; the task stages follow unchanged except that the task image starts FROM that stage.
  BuildKit-only features (a '# syntax=' directive, RUN --mount=type=cache) are dropped for portability.
- build_timeout_sec is at least 5400 s (the desktop stage is no longer prebuilt).
- the task README is the pack's (docs/cuagui-pack/tasks/<task>.md); authoring/ (ticket rendering, mutants,
  calibration scripts), evidence/ and environment/workspace-overlay/ (merged into workspace/ when the task
  was built; the Dockerfile does not use it) stay in the source; macOS metadata and caches are dropped.

Instructions, reference solutions, verifiers, the desktop files, the workspace, the tickets, timeouts,
resources and the network policy are copied unchanged.
"""

import argparse
import hashlib
import json
import re
import shutil
import sys
import tarfile
import tempfile
import tomllib
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from validate_cuagui_pack import BASE_FILES, BASE_STAGE, tree_digest, validate_pack  # noqa: E402

PACK = "cuagui-pack"
VERSION = "1.0.0"
TASKS = ("cuagui-openfront-001", "cuagui-encroissant-001", "cuagui-spliit-001")
TASK_INFO = {
    "cuagui-openfront-001": {
        "project": "OpenFront", "kind": "浏览器即时战略游戏", "stack": "TypeScript、WebGL2（软件渲染）、Vite、Node",
        "upstream": "https://github.com/openfrontio/OpenFrontIO", "base_commit": "ea61f4e5f",
        "license": "AGPL-3.0（代码）、CC BY-SA 4.0（素材）", "upstream_prs": ["#6307", "#6383", "#6436"]},
    "cuagui-encroissant-001": {
        "project": "En Croissant", "kind": "国际象棋桌面应用", "stack": "Tauri 2、React、Mantine、chessground、Rust",
        "upstream": "https://github.com/franciscoBSalgueiro/en-croissant", "base_commit": "5fe403d2",
        "license": "GPL-3.0", "upstream_prs": ["#841", "#839", "#936"]},
    "cuagui-spliit-001": {
        "project": "Spliit", "kind": "分账网站（前后端）", "stack": "Next.js、tRPC、Prisma、PostgreSQL",
        "upstream": "https://github.com/spliit-app/spliit", "base_commit": "c3d8d3e",
        "license": "MIT", "upstream_prs": ["#583", "#584", "#586"]},
}
SOURCE_ONLY_TOP = {"authoring", "evidence", "README.md"}
SOURCE_ONLY_ENV = {"workspace-overlay"}
JUNK_NAMES = {".DS_Store", "__pycache__", ".pytest_cache"}
MIN_BUILD_TIMEOUT = 5400.0
LOCAL_BASE_ARG = "ARG BASE_IMAGE=cuagui/desktop-base"
LOCAL_BASE_FROM = "FROM ${BASE_IMAGE}"
CACHE_MOUNT = re.compile(r"--mount=type=cache,\S+\s+")


def junk(name):
    return name in JUNK_NAMES or name.startswith("._") or name.endswith(".pyc")


def base_stage(base: Path) -> str:
    """The shared desktop (base/Dockerfile) as the first stage, its files under cua-base/."""
    out, froms, copies = [], 0, 0
    for line in (base / "Dockerfile").read_text().splitlines():
        if line.startswith("# cuagui/desktop-base:"):
            line = (f"# Stage {BASE_STAGE}: the isolated desktop shared by the strong-GUI tasks (its files are in "
                    "cua-base/).")
        elif line == "FROM debian:bookworm-slim":
            line = f"FROM debian:bookworm-slim AS {BASE_STAGE}"
            froms += 1
        elif line.startswith("COPY "):
            words = line.split()
            sources, target = words[1:-1], words[-1]
            if sorted(sources) != sorted(BASE_FILES) or target != "/opt/cua/":
                raise ValueError(f"base/Dockerfile: unexpected COPY {line!r}")
            line = "COPY " + " ".join(f"cua-base/{name}" for name in sources) + " " + target
            copies += 1
        elif line.startswith(("FROM ", "ADD ")):
            raise ValueError(f"base/Dockerfile: unexpected instruction {line!r}")
        out.append(line)
    if froms != 1 or copies != 1:
        raise ValueError("base/Dockerfile: expected one FROM debian:bookworm-slim and one COPY")
    return "\n".join(out).rstrip("\n") + "\n"


def task_stages(text: str, name: str) -> tuple[str, list[str]]:
    lines, changes = text.splitlines(), []
    if lines and re.match(r"#\s*syntax\s*=", lines[0]):
        changes.append(f"dropped the BuildKit frontend directive {lines.pop(0).strip()!r}")
    if lines.count(LOCAL_BASE_ARG) != 1 or lines.count(LOCAL_BASE_FROM) != 1:
        raise ValueError(f"{name}: expected one {LOCAL_BASE_ARG!r} and one {LOCAL_BASE_FROM!r}")
    lines.remove(LOCAL_BASE_ARG)
    lines[lines.index(LOCAL_BASE_FROM)] = f"FROM {BASE_STAGE}"
    mounts = 0
    for index, line in enumerate(lines):
        if line.lstrip().startswith("#"):
            line = line.replace("cuagui/desktop-base", f"the {BASE_STAGE} stage")
            line = re.sub(r"\((?:pre-rendered pages, )?authoring/tickets/[\w.]+\)", "(pre-rendered pages in tickets/)",
                          line)
        elif line.startswith("RUN ") and "--mount=type=cache" in line:
            line, count = CACHE_MOUNT.subn("", line)
            mounts += count
        lines[index] = line
    if mounts:
        changes.append(f"dropped {mounts} BuildKit cache mounts (RUN --mount=type=cache); the build stage keeps "
                       "its cargo registry and target directory in its layers")
    result = "\n".join(lines).strip("\n") + "\n"
    for marker in ("BASE_IMAGE", "cuagui/", "authoring/", "--mount="):
        if marker in result:
            raise ValueError(f"{name}: {marker!r} left in the task stages")
    return result, changes


def portable_dockerfile(source_text: str, base: Path, name: str) -> tuple[str, list[str]]:
    stages, changes = task_stages(source_text, name)
    header = (
        f"# {name}: self-contained image of the {PACK} task. The build context is this environment/ directory.\n"
        f"# The first stage ({BASE_STAGE}) builds the shared isolated desktop from debian:bookworm-slim with the\n"
        f"# files in cua-base/; the task stages follow and the task image starts FROM {BASE_STAGE}.\n\n"
    )
    return header + base_stage(base) + "\n# ===== task stages =====\n" + stages, changes


def patch_task_toml(text: str, name: str) -> tuple[str, list[str]]:
    config, changes = tomllib.loads(text), []
    timeout = config["environment"].get("build_timeout_sec", 0.0)
    if timeout < MIN_BUILD_TIMEOUT:
        text, count = re.subn(r"(?m)^build_timeout_sec = [\d.]+$", f"build_timeout_sec = {MIN_BUILD_TIMEOUT}", text)
        if count != 1:
            raise ValueError(f"{name}: cannot raise build_timeout_sec")
        changes.append(f"build_timeout_sec {timeout:g} -> {MIN_BUILD_TIMEOUT:g}")
    tomllib.loads(text)
    return text, changes


def copy_tree(source: Path, destination: Path) -> dict:
    """Copy a source task without the source-only parts; returns what was left out."""
    left_out = {"source_only": [], "junk": 0}
    for path in sorted(source.rglob("*")):
        relative = path.relative_to(source)
        parts = relative.parts
        if parts[0] in SOURCE_ONLY_TOP or (parts[0] == "environment" and len(parts) > 1 and parts[1] in SOURCE_ONLY_ENV):
            if len(parts) == 1 or (parts[0] == "environment" and len(parts) == 2):
                left_out["source_only"].append(relative.as_posix())
            continue
        if any(junk(part) for part in parts):
            left_out["junk"] += int(path.is_file())
            continue
        target = destination / relative
        if path.is_symlink():
            link = path.readlink()
            if link.is_absolute() or not (path.parent / link).resolve().is_relative_to(source.resolve()):
                raise ValueError(f"symlink leaves the task: {path} -> {link}")
            target.parent.mkdir(parents=True, exist_ok=True)
            target.symlink_to(link)
        elif path.is_dir():
            target.mkdir(parents=True, exist_ok=True)
        elif path.is_file():
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, target)
    return left_out


def export_task(source: Path, base: Path, docs: Path, destination: Path) -> dict:
    name = source.name
    destination.mkdir(parents=True)
    left_out = copy_tree(source, destination)
    environment = destination / "environment"
    (environment / "cua-base").mkdir()
    for file_name in BASE_FILES:
        shutil.copy2(base / file_name, environment / "cua-base" / file_name)
    dockerfile, docker_changes = portable_dockerfile((environment / "Dockerfile").read_text(), base, name)
    (environment / "Dockerfile").write_text(dockerfile)
    toml_text, toml_changes = patch_task_toml((destination / "task.toml").read_text(), name)
    (destination / "task.toml").write_text(toml_text)
    shutil.copy2(docs / "tasks" / f"{name}.md", destination / "README.md")
    config = tomllib.loads(toml_text)
    environment_config = config["environment"]
    return {
        "id": name, **TASK_INFO[name],
        "steps": [step["name"] for step in config["steps"]],
        "resources": {key: environment_config.get(key) for key in ("cpus", "memory_mb", "storage_mb")},
        "build_timeout_sec": environment_config.get("build_timeout_sec"),
        "agent_timeout_sec": config["agent"]["timeout_sec"],
        "verifier_timeout_sec": config["verifier"]["timeout_sec"],
        "source_tree_sha256": tree_digest(source),
        "changes": [f"Dockerfile: inline {BASE_STAGE} stage (environment/cua-base/) instead of cuagui/desktop-base",
                    *docker_changes, *toml_changes, "README.md replaced by the pack's task README"],
        "left_out": left_out,
    }


def write_checksums(root: Path):
    lines = [f"{hashlib.sha256(path.read_bytes()).hexdigest()}  {path.relative_to(root).as_posix()}\n"
             for path in sorted(root.rglob("*")) if path.is_file() and path.name != "SHA256SUMS"]
    (root / "SHA256SUMS").write_text("".join(lines))


def archive_pack(root: Path) -> Path:
    archive = root.with_name(root.name + ".tar.gz")
    with tarfile.open(archive, "w:gz", format=tarfile.PAX_FORMAT) as tar:
        tar.add(root, arcname=root.name)
    archive.with_name(archive.name + ".sha256").write_text(
        f"{hashlib.sha256(archive.read_bytes()).hexdigest()}  {archive.name}\n")
    return archive


def export(args):
    output = args.output.resolve()
    if output.exists():
        sys.exit(f"Output exists; choose a new directory to preserve it: {output}")
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".cuagui-pack-", dir=output.parent) as temp:
        staging = Path(temp) / output.name
        tasks = [export_task(args.source / name, args.base, args.docs, staging / "tasks" / name) for name in TASKS]
        (staging / "tools").mkdir()
        shutil.copy2(Path(__file__).resolve().parent / "validate_cuagui_pack.py", staging / "tools")
        shutil.copy2(args.docs / "README.md", staging / "README.md")
        (staging / "MANIFEST.json").write_text(json.dumps({
            "pack": PACK, "version": args.version, "harbor_version": "0.24.0",
            "format": "multi-step Harbor tasks (schema 1.4); one self-contained Dockerfile per task; separate verifier",
            "created_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "tasks": tasks,
            "source": "examples/harbor/gui-demo (tasks/, base/) via scripts/build_cuagui_pack.py",
            "runtime_validation": "pending",
        }, ensure_ascii=False, indent=2) + "\n")
        report = validate_pack(staging)
        if report["errors"]:
            sys.exit("Export validation failed:\n" + "\n".join(report["errors"]))
        shutil.move(str(staging), output)
    print(json.dumps({"exported": str(output), "tasks": {t["id"]: tree_digest(output / "tasks" / t["id"]) for t in tasks},
                      "warnings": report["warnings"]}, indent=2, ensure_ascii=False))


def finalize(args):
    root = args.pack.resolve()
    evidence = args.evidence.resolve()
    runtime = json.loads((evidence / "validation.json").read_text())
    manifest = json.loads((root / "MANIFEST.json").read_text())
    for task in manifest["tasks"]:
        digest = tree_digest(root / "tasks" / task["id"])
        tested = {run["task_tree_sha256"] for run in runtime["runs"] if run["task"] == task["id"]}
        if tested != {digest}:
            sys.exit(f"{task['id']}: the exported task differs from the copy the evidence was run on")
    # finalize can be run again: drop what an earlier run generated before validating anew.
    for generated in ("SHA256SUMS", "validation.json", "VALIDATION.md"):
        (root / generated).unlink(missing_ok=True)
    for old in (root.with_name(root.name + ".tar.gz"), root.with_name(root.name + ".tar.gz.sha256")):
        old.unlink(missing_ok=True)
    if (root / "evidence").exists():
        shutil.rmtree(root / "evidence")
    shutil.copytree(evidence, root / "evidence")
    shutil.copy2(evidence / "README.md", root / "VALIDATION.md")
    manifest["runtime_validation"] = "VALIDATION.md and evidence/"
    (root / "MANIFEST.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
    static = validate_pack(root, harbor=args.harbor)
    if static["errors"]:
        sys.exit("Validation failed:\n" + "\n".join(static["errors"]))
    (root / "validation.json").write_text(json.dumps({"static_validation": static, "runtime_validation": runtime},
                                                     ensure_ascii=False, indent=2) + "\n")
    # Running tools/validate_cuagui_pack.py inside the pack leaves a __pycache__ next to it: never ship it.
    for cache in sorted(root.rglob("__pycache__"), reverse=True):
        shutil.rmtree(cache)
    for path in [*root.rglob("*.pyc"), *root.rglob("._*"), *root.rglob(".DS_Store")]:
        path.unlink()
    write_checksums(root)
    sys.dont_write_bytecode = True
    final = validate_pack(root)
    if final["errors"]:
        sys.exit("Checksum validation failed:\n" + "\n".join(final["errors"]))
    if any(root.rglob("__pycache__")):
        sys.exit("a __pycache__ appeared in the pack after the checksums were written")
    print(f"Archive: {archive_pack(root)}")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    e = sub.add_parser("export")
    e.add_argument("--source", type=Path, required=True, help="directory with the source task trees")
    e.add_argument("--base", type=Path, required=True, help="the shared desktop (base/: Dockerfile and files)")
    e.add_argument("--docs", type=Path, required=True, help="docs/cuagui-pack: README.md and tasks/<task>.md")
    e.add_argument("--output", type=Path, required=True)
    e.add_argument("--version", default=VERSION)
    f = sub.add_parser("finalize")
    f.add_argument("pack", type=Path)
    f.add_argument("--evidence", type=Path, required=True,
                   help="runtime validation (README.md, validation.json, per-run files), copied in as evidence/")
    f.add_argument("--harbor", action="store_true", help="also run Harbor's task parser (Harbor installed)")
    args = parser.parse_args()
    export(args) if args.command == "export" else finalize(args)


if __name__ == "__main__":
    main()
