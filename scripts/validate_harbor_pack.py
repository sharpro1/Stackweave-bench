#!/usr/bin/env python3
"""Validate the portable three-task Harbor pack (Python 3.11+).

This checks files and configuration; it does not build images or run verifiers.
Use --harbor in an environment containing Harbor for its native task parser too.
"""

from __future__ import annotations

import argparse
import glob
import hashlib
import ipaddress
import json
import re
import shlex
import shutil
import subprocess
import sys
from pathlib import Path, PurePosixPath

TASK_IDS = (
    "cua-code-fix-tests",
    "cua-fullstack-taskboard",
    "cuaswe-2048-seeded-restart-parity",
)
GAME_ID = TASK_IDS[-1]
REQUIRED = (
    "instruction.md", "task.toml", "environment/Dockerfile",
    "solution/solve.sh", "tests/test.sh",
)
IMPORTED = (
    "instruction.md", "environment/game", "environment/private/parity_service.py",
    "solution/gold.patch", "tests/negative.patch", "tests/verifier",
    "environment/game/serve.py", "tests/verifier/check_seeded_restart.py",
    "upstream-provenance.json",
)
OFFICIAL_IMAGES = {
    "alpine", "amazonlinux", "archlinux", "busybox", "centos", "debian",
    "fedora", "node", "oraclelinux", "python", "rockylinux", "ubuntu",
}


def local_registry(image: str) -> bool:
    """Recognize image registries that depend on the author's local network."""
    if "/" not in image:
        return False
    registry = image.split("/", 1)[0]
    host = registry.partition("]")[0].lstrip("[") if registry.startswith("[") else registry.split(":", 1)[0]
    if host == "localhost" or host.endswith((".localhost", ".local")):
        return True
    try:
        address = ipaddress.ip_address(host)
        return address.is_private or address.is_loopback or address.is_link_local
    except ValueError:
        return False


def inside(path: Path, root: Path) -> bool:
    try:
        path.resolve().relative_to(root.resolve())
        return True
    except ValueError:
        return False


def instructions(path: Path):
    """Read ordinary Dockerfile instructions, including backslash continuation."""
    pending = ""
    start = 0
    for number, raw in enumerate(path.read_text().splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if not pending:
            start = number
        if line.endswith("\\"):
            pending += line[:-1] + " "
            continue
        line = pending + line
        pending = ""
        parts = line.split(None, 1)
        yield start, parts[0].upper(), parts[1] if len(parts) > 1 else ""
    if pending:
        raise ValueError(f"line {start}: unfinished Dockerfile continuation")


def check_dockerfile(task: Path, missing_imports: set[str]) -> list[str]:
    errors = []
    environment = task / "environment"
    dockerfile = environment / "Dockerfile"
    if not dockerfile.is_file():
        return errors
    stages = set()
    arguments = {}
    from_count = 0
    try:
        for number, instruction, value in instructions(dockerfile):
            label = f"environment/Dockerfile:{number}"
            if instruction == "ARG" and "=" in value:
                key, default = value.split("=", 1)
                arguments[key] = default.strip('"\'')
            elif instruction == "FROM":
                from_count += 1
                parts = shlex.split(value)
                while parts and parts[0].startswith("--"):
                    parts.pop(0)
                if not parts:
                    errors.append(f"{label}: FROM has no image")
                    continue
                image = re.sub(
                    r"\$\{([A-Za-z_][A-Za-z0-9_]*)\}|\$([A-Za-z_][A-Za-z0-9_]*)",
                    lambda match: arguments.get(match[1] or match[2], match[0]),
                    parts[0],
                )
                repository = image.split("@", 1)[0].split(":", 1)[0]
                if "$" in image or local_registry(image) or (
                    image != "scratch" and image.lower() not in stages
                    and "/" not in image and repository not in OFFICIAL_IMAGES
                ):
                    errors.append(f"{label}: unresolved or local-only FROM image {image!r}")
                if len(parts) >= 3 and parts[1].upper() == "AS":
                    stages.add(parts[2].lower())
            elif instruction in {"COPY", "ADD"}:
                from_stage = False
                while value.startswith("--"):
                    flag, separator, value = value.partition(" ")
                    if not separator:
                        raise ValueError(f"{label}: missing COPY/ADD operands")
                    from_stage |= flag.startswith("--from=")
                    value = value.lstrip()
                operands = json.loads(value) if value.startswith("[") else shlex.split(value)
                if len(operands) < 2 or not all(isinstance(item, str) for item in operands):
                    raise ValueError(f"{label}: invalid COPY/ADD operands")
                if from_stage:
                    continue
                for source in operands[:-1]:
                    if instruction == "ADD" and re.match(r"(?:https?://|git@|git://)", source):
                        continue
                    relative = PurePosixPath(source)
                    if relative.is_absolute() or ".." in relative.parts or not inside(environment / source, environment):
                        errors.append(f"{label}: COPY/ADD source escapes environment: {source!r}")
                        continue
                    matches = [Path(item) for item in glob.glob(str(environment / source), include_hidden=True)]
                    if not matches:
                        candidate = "environment/" + source.rstrip("/")
                        expected_missing = any(candidate == item or candidate.startswith(item + "/") for item in missing_imports)
                        if not expected_missing:
                            errors.append(f"{label}: missing COPY/ADD source {source!r}")
                    for match in matches:
                        if not inside(match, environment):
                            errors.append(f"{label}: COPY/ADD symlink escapes environment: {source!r}")
    except (OSError, ValueError, TypeError) as exc:
        errors.append(f"Dockerfile parsing failed: {exc}")
    if not from_count:
        errors.append("environment/Dockerfile: missing FROM instruction")
    return errors


def check_environment(task: Path) -> list[str]:
    errors = []
    environment = task / "environment"
    if not environment.is_dir():
        return errors
    forbidden_dirs = {"solution", "tests", ".ssh", ".aws", ".git"}
    forbidden_files = {"id_rsa", "id_ed25519", "credentials", "credentials.json"}
    for path in environment.rglob("*"):
        relative = path.relative_to(environment)
        if path.is_symlink() and not inside(path, environment):
            errors.append(f"environment/{relative}: symlink escapes build context")
        if any(part in forbidden_dirs for part in relative.parts):
            if path.name in forbidden_dirs:
                errors.append(f"environment/{relative}: evaluation/private directory in build context")
            continue
        lower = path.name.lower()
        if lower in {"docker-compose.yaml", "docker-compose.yml", "compose.yaml", "compose.yml"}:
            errors.append(f"environment/{relative}: task Compose files are forbidden")
        if lower in forbidden_files or lower == ".env" or (lower.startswith(".env.") and lower != ".env.example") or path.suffix.lower() in {".pem", ".key"}:
            errors.append(f"environment/{relative}: credential-like file in build context")
        if path.is_file() and path.stat().st_size < 1_000_000:
            content = path.read_bytes()
            if re.search(rb"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----", content):
                errors.append(f"environment/{relative}: private key material in build context")
    return errors


def check_shells(task: Path) -> list[str]:
    errors = []
    for path in sorted(task.rglob("*.sh")):
        if not path.is_file() or not inside(path, task):
            continue
        first = path.read_text(errors="replace").splitlines()[:1]
        shell = "bash" if first and "bash" in first[0] else "sh"
        executable = shutil.which(shell)
        if not executable:
            errors.append(f"cannot syntax-check {path.relative_to(task)}: {shell} unavailable")
            continue
        result = subprocess.run([executable, "-n", str(path)], text=True, capture_output=True)
        if result.returncode:
            errors.append(f"{path.relative_to(task)}: shell syntax error: {result.stderr.strip()}")
    return errors


def check_checksums(root: Path) -> list[str]:
    errors = []
    for manifest in sorted(root.rglob("SHA256SUMS")):
        for number, line in enumerate(manifest.read_text().splitlines(), 1):
            if not line.strip() or line.startswith("#"):
                continue
            match = re.fullmatch(r"([0-9a-fA-F]{64}) [ *](.+)", line)
            if not match:
                errors.append(f"{manifest.relative_to(root)}:{number}: invalid SHA256SUMS entry")
                continue
            digest, name = match.groups()
            target = manifest.parent / name
            if Path(name).is_absolute() or not inside(target, manifest.parent):
                errors.append(f"{manifest.relative_to(root)}:{number}: checksum path escapes its directory")
            elif not target.is_file():
                errors.append(f"{manifest.relative_to(root)}: missing checksummed file {name}")
            elif hashlib.sha256(target.read_bytes()).hexdigest() != digest.lower():
                errors.append(f"{manifest.relative_to(root)}: SHA256 mismatch for {name}")
    return errors


def validate_pack(root: Path, allow_unimported: bool = False, harbor: bool = False) -> dict:
    root = root.resolve()
    report = {"pack": str(root), "status": "failed", "ready": 0, "total": len(TASK_IDS), "ready_summary": "0/3", "harbor_parser": harbor, "errors": [], "warnings": [], "tasks": []}
    errors = report["errors"]
    try:
        import tomllib
    except ImportError:
        errors.append("Python 3.11+ is required for the standard-library TOML parser")
        return report
    native_task = None
    if harbor:
        try:
            from harbor.models.task.task import Task
            native_task = Task
        except ImportError as exc:
            errors.append(f"--harbor requires Harbor installed in this Python environment: {exc}")
    for relative in ("README.md", "tools/import_cuaswe.py"):
        if not (root / relative).is_file():
            errors.append(f"missing pack file: {relative}")
    for task_id in TASK_IDS:
        task = root / "tasks" / task_id
        item = {"task": task_id, "ready": False, "errors": [], "warnings": [], "missing_imports": []}
        report["tasks"].append(item)
        task_errors = item["errors"]
        if not task.is_dir():
            task_errors.append("missing task directory")
            continue
        missing = set()
        if task_id == GAME_ID:
            for name in IMPORTED:
                path = task / name
                if name in {"environment/game", "tests/verifier"}:
                    present = path.is_dir()
                else:
                    present = path.is_file() and path.stat().st_size > 0
                if not present:
                    missing.add(name)
        item["missing_imports"] = sorted(missing)
        if missing:
            message = "CUA-SWE import incomplete; run tools/import_cuaswe.py: " + ", ".join(sorted(missing))
            item["warnings" if allow_unimported else "errors"].append(message)
        for relative in REQUIRED:
            if not (task / relative).is_file() and relative not in missing:
                task_errors.append(f"missing required file: {relative}")
        config_path = task / "task.toml"
        if config_path.is_file():
            try:
                config = tomllib.loads(config_path.read_text())
                if not isinstance(config.get("environment"), dict):
                    task_errors.append("task.toml must declare [environment]")
                if config.get("environment", {}).get("docker_image"):
                    task_errors.append("self-contained pack must build environment/Dockerfile, not depend on docker_image")
            except (OSError, ValueError) as exc:
                task_errors.append(f"invalid task.toml: {exc}")
        for path in task.glob("*compose*.y*ml"):
            task_errors.append(f"{path.name}: task Compose files are forbidden")
        task_errors.extend(check_environment(task))
        task_errors.extend(check_dockerfile(task, missing))
        task_errors.extend(check_shells(task))
        test = task / "tests/test.sh"
        if test.is_file():
            content = test.read_text()
            if "/logs/verifier" not in content or "reward.txt" not in content:
                task_errors.append("tests/test.sh must write /logs/verifier/reward.txt")
        if native_task is not None and not missing:
            try:
                native_task(task)
                if not native_task.is_valid_dir(task):
                    task_errors.append("Harbor Task.is_valid_dir rejected the task")
            except Exception as exc:
                task_errors.append(f"Harbor task parser rejected task: {type(exc).__name__}: {exc}")
        item["ready"] = not task_errors and not missing
        report["ready"] += int(item["ready"])
    if root.is_dir():
        errors.extend(check_checksums(root))
    for item in report["tasks"]:
        errors.extend(f"{item['task']}: {message}" for message in item["errors"])
        report["warnings"].extend(f"{item['task']}: {message}" for message in item["warnings"])
    report["ready_summary"] = f"{report['ready']}/{report['total']}"
    if not errors:
        report["status"] = "passed" if report["ready"] == report["total"] else "incomplete"
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pack", type=Path, nargs="?", default=Path("deliverables/cua-harbor-pack-v2"))
    parser.add_argument("--allow-unimported", action="store_true", help="permit only missing upstream game files; still report ready=2/3")
    parser.add_argument("--harbor", action="store_true", help="also validate with the installed Harbor native task parser")
    parser.add_argument("--output", type=Path, help="also write the JSON report to this path")
    args = parser.parse_args()
    report = validate_pack(args.pack, args.allow_unimported, args.harbor)
    rendered = json.dumps(report, indent=2, ensure_ascii=False) + "\n"
    print(rendered, end="")
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered)
    return int(bool(report["errors"]))


if __name__ == "__main__":
    sys.exit(main())
