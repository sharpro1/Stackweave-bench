#!/usr/bin/env python3
"""Validate the CUA-StackWeave Harbor pack (Python 3.11+).

Checks files and configuration: multi-step layout, self-contained Dockerfiles (public base images only,
COPY sources inside the build context, no Compose), the Kubernetes permission adaptations (entrypoint and
hooks switch to the desktop user when started as root, verifier user pinned), shell syntax and checksums.
It does not build images or run verifiers. Use --harbor in a Python environment that has Harbor installed
to run Harbor's own task parser as well.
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

# Docker Hub official images (no namespace) the task Dockerfiles may start from.
OFFICIAL_IMAGES = {
    "alpine", "busybox", "debian", "ubuntu", "node", "python", "golang", "rust", "php",
    "postgres", "redis", "nginx",
}
LOCAL_IMAGE_MARKERS = ("cua-evolution:", "cua-local:", "cua-handoff:", "cua-desktop-poc:", "${BASE_IMAGE}")
DROP_LINE = "exec /usr/local/bin/cua-as-desktop /bin/sh /app/harbor-gui-entrypoint.sh"
HELPER = "/usr/local/bin/cua-as-desktop "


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
    """Read Dockerfile instructions, joining backslash continuations."""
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


def check_dockerfile(task: Path) -> list[str]:
    errors = []
    environment = task / "environment"
    dockerfile = environment / "Dockerfile"
    if not dockerfile.is_file():
        return ["missing environment/Dockerfile"]
    text = dockerfile.read_text()
    for marker in LOCAL_IMAGE_MARKERS:
        if marker in text:
            errors.append(f"environment/Dockerfile: local base image reference {marker!r}")
    stages, arguments, entrypoints, from_count = set(), {}, [], 0
    try:
        for number, instruction, value in instructions(dockerfile):
            label = f"environment/Dockerfile:{number}"
            if instruction == "ARG" and "=" in value and not from_count:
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
                    image.lower() not in stages and "/" not in image and repository not in OFFICIAL_IMAGES
                ):
                    errors.append(f"{label}: unresolved or local-only FROM image {image!r}")
                if len(parts) >= 3 and parts[1].upper() == "AS":
                    stages.add(parts[2].lower())
            elif instruction == "ENTRYPOINT":
                entrypoints.append(value)
            elif instruction in {"COPY", "ADD"}:
                from_stage = False
                while value.startswith("--"):
                    flag, separator, value = value.partition(" ")
                    if not separator:
                        raise ValueError(f"{label}: missing COPY/ADD operands")
                    from_stage |= flag.startswith("--from=")
                    value = value.lstrip()
                operands = json.loads(value) if value.startswith("[") else shlex.split(value)
                if len(operands) < 2:
                    raise ValueError(f"{label}: invalid COPY/ADD operands")
                if from_stage:
                    continue
                for source in operands[:-1]:
                    relative = PurePosixPath(source)
                    if relative.is_absolute() or ".." in relative.parts or not inside(environment / source, environment):
                        errors.append(f"{label}: COPY/ADD source escapes environment: {source!r}")
                        continue
                    matches = [Path(item) for item in glob.glob(str(environment / source), include_hidden=True)]
                    if not matches:
                        errors.append(f"{label}: missing COPY/ADD source {source!r}")
                    for match in matches:
                        if not inside(match, environment):
                            errors.append(f"{label}: COPY/ADD symlink escapes environment: {source!r}")
    except (OSError, ValueError, TypeError) as exc:
        errors.append(f"Dockerfile parsing failed: {exc}")
    if not from_count:
        errors.append("environment/Dockerfile: missing FROM instruction")
    if "cua-desktop" not in stages or "cua-evolution" not in stages:
        errors.append("environment/Dockerfile: missing the inline cua-desktop / cua-evolution stages")
    if not entrypoints or "/app/harbor-gui-entrypoint.sh" not in entrypoints[-1]:
        errors.append("environment/Dockerfile: the final ENTRYPOINT is not /app/harbor-gui-entrypoint.sh")
    if "COPY runtime/cua-as-desktop.sh /usr/local/bin/cua-as-desktop" not in text:
        errors.append("environment/Dockerfile: does not install cua-as-desktop")
    return errors


def check_environment(task: Path) -> tuple[list[str], list[str]]:
    errors, warnings = [], []
    environment = task / "environment"
    for path in environment.rglob("*"):
        relative = path.relative_to(environment)
        if path.is_symlink() and not inside(path, environment):
            errors.append(f"environment/{relative}: symlink escapes build context")
        if relative.parts[0] in {"solution", "tests"} or any(part in {".ssh", ".aws"} for part in relative.parts):
            errors.append(f"environment/{relative}: evaluation/private directory in build context")
        if path.name == ".git" and path.is_dir():
            errors.append(f"environment/{relative}: git metadata in build context")
        lower = path.name.lower()
        if lower in {"docker-compose.yaml", "docker-compose.yml", "compose.yaml", "compose.yml"} and len(relative.parts) == 1:
            errors.append(f"environment/{relative}: task Compose files are forbidden")
        if not path.is_file() or "node_modules" in relative.parts:
            continue
        if lower in {"id_rsa", "id_ed25519", "credentials", "credentials.json"} or path.suffix.lower() in {".pem", ".key"}:
            warnings.append(f"environment/{relative}: credential-like file name (review)")
        elif lower == ".env":
            warnings.append(f"environment/{relative}: .env file (review: sandbox configuration only)")
        if path.stat().st_size < 1_000_000 and re.search(
                rb"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----", path.read_bytes()):
            warnings.append(f"environment/{relative}: private key marker (review)")
    return errors, warnings


def check_adaptation(task: Path, config: dict) -> list[str]:
    errors = []
    environment = task / "environment"
    helper = environment / "runtime/cua-as-desktop.sh"
    if not helper.is_file():
        errors.append("environment/runtime/cua-as-desktop.sh missing")
    entrypoint = environment / "harbor-gui-entrypoint.sh"
    if not entrypoint.is_file() or DROP_LINE not in entrypoint.read_text():
        errors.append("harbor-gui-entrypoint.sh does not switch to desktop when started as root")
    session = environment / "task-session.sh"
    if session.is_file():
        for line in session.read_text().splitlines():
            words = line.split()
            if words and words[0] == "code" and "--user-data-dir" not in line:
                errors.append("task-session.sh: VS Code started without --user-data-dir (refuses root)")
            if words and words[0] == "chromium" and "--no-sandbox" not in line:
                errors.append("task-session.sh: Chromium started without --no-sandbox (refuses root)")
    if config.get("agent", {}).get("user") != "desktop":
        errors.append("task.toml: [agent] user is not desktop")
    if config.get("verifier", {}).get("user") != "desktop":
        errors.append("task.toml: [verifier] user is not desktop")
    for step in config.get("steps", []):
        healthcheck = (step.get("healthcheck") or {}).get("command", "")
        if healthcheck and "cua_trajectory.py start" in healthcheck and not healthcheck.startswith(HELPER):
            errors.append(f"task.toml: step {step.get('name')} healthcheck starts the recorder as the exec user")
        for hook in (step.get("verifier") or {}).get("collect", []):
            if hook.get("user") in (None, "root", 0):
                errors.append(f"task.toml: step {step.get('name')} collect hook has no non-root user")
    return errors


def check_shells(task: Path) -> list[str]:
    errors = []
    candidates = [*sorted((task / "environment").glob("*.sh")), *sorted((task / "environment/runtime").glob("*.sh")),
                  *sorted(task.glob("steps/*/solution/solve.sh")), *sorted(task.glob("steps/*/tests/*.sh"))]
    run_sh = task / "environment/workspace/run.sh"
    if run_sh.is_file():
        candidates.append(run_sh)
    for path in candidates:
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


def tree_digest(directory: Path) -> str:
    """SHA-256 over every file (path and content) and directory of a task tree, to tie evidence to inputs."""
    digest = hashlib.sha256()
    for path in sorted(directory.rglob("*")):
        relative = path.relative_to(directory).as_posix()
        if path.is_symlink():
            digest.update(f"L {relative} {path.readlink()}\n".encode())
        elif path.is_dir():
            digest.update(f"D {relative}\n".encode())
        else:
            digest.update(f"F {relative} {hashlib.sha256(path.read_bytes()).hexdigest()}\n".encode())
    return digest.hexdigest()


def check_checksums(root: Path) -> list[str]:
    errors = []
    manifest = root / "SHA256SUMS"
    if not manifest.is_file():
        return errors
    for number, line in enumerate(manifest.read_text().splitlines(), 1):
        if not line.strip():
            continue
        match = re.fullmatch(r"([0-9a-fA-F]{64}) [ *](.+)", line)
        if not match:
            errors.append(f"SHA256SUMS:{number}: invalid entry")
            continue
        digest, name = match.groups()
        target = root / name
        if Path(name).is_absolute() or not inside(target, root):
            errors.append(f"SHA256SUMS:{number}: path escapes the pack")
        elif not target.is_file():
            errors.append(f"SHA256SUMS: missing file {name}")
        elif hashlib.sha256(target.read_bytes()).hexdigest() != digest.lower():
            errors.append(f"SHA256SUMS: SHA256 mismatch for {name}")
    return errors


def validate_task(task: Path, native_task) -> dict:
    import tomllib
    item = {"task": task.name, "ready": False, "steps": [], "errors": [], "warnings": []}
    errors = item["errors"]
    try:
        config = tomllib.loads((task / "task.toml").read_text())
    except (OSError, ValueError) as exc:
        errors.append(f"invalid task.toml: {exc}")
        return item
    if config.get("schema_version") != "1.4":
        errors.append("task.toml: schema_version is not 1.4")
    if not isinstance(config.get("environment"), dict):
        errors.append("task.toml must declare [environment]")
    elif config["environment"].get("docker_image"):
        errors.append("self-contained pack must build environment/Dockerfile, not use docker_image")
    steps = config.get("steps") or []
    if not steps:
        errors.append("task.toml: no [[steps]]")
    for step in steps:
        name = step.get("name", "")
        item["steps"].append(name)
        for relative in ("instruction.md", "solution/solve.sh", "tests/test.sh"):
            if not (task / "steps" / name / relative).is_file():
                errors.append(f"steps/{name}/{relative} missing")
        test = task / "steps" / name / "tests/test.sh"
        if test.is_file():
            content = test.read_text()
            if "/logs/verifier" not in content or not re.search(r"reward\.(json|txt)", content):
                errors.append(f"steps/{name}/tests/test.sh must write /logs/verifier/reward.json or reward.txt")
    for path in [*task.glob("*compose*.y*ml"), *(task / "environment").glob("*compose*.y*ml")]:
        errors.append(f"{path.relative_to(task)}: task Compose files are forbidden")
    env_errors, env_warnings = check_environment(task)
    errors.extend(env_errors)
    item["warnings"].extend(env_warnings)
    errors.extend(check_dockerfile(task))
    errors.extend(check_adaptation(task, config))
    errors.extend(check_shells(task))
    if native_task is not None:
        try:
            native_task(task)
            if not native_task.is_valid_dir(task):
                errors.append("Harbor Task.is_valid_dir rejected the task")
        except Exception as exc:
            errors.append(f"Harbor task parser rejected task: {type(exc).__name__}: {exc}")
    item["ready"] = not errors
    return item


def validate_pack(root: Path, harbor: bool = False) -> dict:
    root = root.resolve()
    report = {"pack": str(root), "status": "failed", "ready": 0, "total": 0, "ready_summary": "0/0",
              "harbor_parser": harbor, "errors": [], "warnings": [], "tasks": []}
    if sys.version_info < (3, 11):
        report["errors"].append("Python 3.11+ is required for the standard-library TOML parser")
        return report
    native_task = None
    if harbor:
        try:
            from harbor.models.task.task import Task
            native_task = Task
        except ImportError as exc:
            report["errors"].append(f"--harbor requires Harbor installed in this Python environment: {exc}")
    for relative in ("README.md", "MANIFEST.json"):
        if not (root / relative).is_file():
            report["errors"].append(f"missing pack file: {relative}")
    expected = []
    if (root / "MANIFEST.json").is_file():
        expected = json.loads((root / "MANIFEST.json").read_text()).get("tasks", [])
    present = sorted(p.name for p in (root / "tasks").iterdir() if p.is_dir()) if (root / "tasks").is_dir() else []
    for name in sorted(set(expected) - set(present)):
        report["errors"].append(f"{name}: listed in MANIFEST.json but missing")
    for name in sorted(set(present) - set(expected)):
        report["errors"].append(f"{name}: task directory not listed in MANIFEST.json")
    for name in present:
        item = validate_task(root / "tasks" / name, native_task)
        report["tasks"].append(item)
        report["ready"] += int(item["ready"])
        report["errors"].extend(f"{name}: {message}" for message in item["errors"])
        report["warnings"].extend(f"{name}: {message}" for message in item["warnings"])
    report["errors"].extend(check_checksums(root))
    report["total"] = len(present)
    report["ready_summary"] = f"{report['ready']}/{report['total']}"
    if not report["errors"]:
        report["status"] = "passed"
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("pack", type=Path, nargs="?", default=Path("."))
    parser.add_argument("--harbor", action="store_true", help="also run the installed Harbor task parser")
    parser.add_argument("--output", type=Path, help="also write the JSON report to this path")
    args = parser.parse_args()
    report = validate_pack(args.pack, args.harbor)
    rendered = json.dumps(report, indent=2, ensure_ascii=False) + "\n"
    print(rendered, end="")
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered)
    return int(bool(report["errors"]))


if __name__ == "__main__":
    sys.exit(main())
