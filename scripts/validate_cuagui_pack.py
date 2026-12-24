#!/usr/bin/env python3
"""Validate the CUA strong-GUI Harbor pack (cuagui-pack), Python 3.11+.

Checks that every task is a closure and keeps the strong-GUI design:

- layout: schema 1.4, [[steps]] with instruction.md, solution/solve.sh and tests/test.sh per step;
- build: environment/Dockerfile only starts from public images or its own stages, builds the shared
  desktop as the inline stage cua-desktop-base (files in environment/cua-base/), every COPY/ADD source lies
  inside environment/, no Compose file, no BuildKit-only features (cache mounts, # syntax=);
- strong GUI: each step has a support ticket (environment/tickets/<step>/*.png) that the image installs for
  the ref user only, a step healthcheck that starts the step (sh /opt/cua/step-start.sh <step>), collect hooks
  that stop the recorder, the agent runs as desktop, the verifier in a separate environment;
- hygiene: no macOS metadata, caches, git metadata, evaluation files or key-like strings in the build context;
- shell and Python syntax of the scripts, and SHA256SUMS when present.

It does not build images or run verifiers. With --harbor (in a Python environment that has Harbor 0.24
installed) it also runs Harbor's own task parser.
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
import unicodedata
from pathlib import Path, PurePosixPath

# Docker Hub official images (no namespace) the task Dockerfiles may start from.
OFFICIAL_IMAGES = {"debian", "ubuntu", "node", "python", "rust", "golang", "alpine"}
BASE_STAGE = "cua-desktop-base"
BASE_FILES = ("gui_server.py", "gui.py", "appctl.py", "cua_trajectory.py", "entrypoint.sh", "step-start.sh",
              "step-helper.sh", "ticket.sh")
LOCAL_MARKERS = ("cuagui/", "BASE_IMAGE")
JUNK_NAMES = {".DS_Store", "__pycache__", ".pytest_cache"}
KEY_PATTERNS = (
    re.compile(rb"sk-[A-Za-z0-9_-]{32,}"),
    re.compile(rb"ANTHROPIC_(?:AUTH_TOKEN|API_KEY)=[A-Za-z0-9_-]{16,}"),
    re.compile(rb"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
)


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
    """Read Dockerfile instructions, joining backslash continuations (comments inside them are skipped)."""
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
    for marker in LOCAL_MARKERS:
        if marker in text:
            errors.append(f"environment/Dockerfile: local base image reference {marker!r}")
    if re.search(r"(?m)^#\s*syntax\s*=", text):
        errors.append("environment/Dockerfile: '# syntax=' directive (pulls a frontend image; not portable)")
    stages, entrypoints, task_from = [], [], 0
    try:
        for number, instruction, value in instructions(dockerfile):
            label = f"environment/Dockerfile:{number}"
            if instruction == "FROM":
                parts = shlex.split(value)
                while parts and parts[0].startswith("--"):
                    parts.pop(0)
                if not parts:
                    errors.append(f"{label}: FROM has no image")
                    continue
                image = parts[0]
                repository = image.split("@", 1)[0].split(":", 1)[0]
                if image.lower() == BASE_STAGE:
                    task_from += 1
                elif "$" in image or local_registry(image) or (
                        image.lower() not in stages and "/" not in image and repository not in OFFICIAL_IMAGES):
                    errors.append(f"{label}: unresolved or local-only FROM image {image!r}")
                if len(parts) >= 3 and parts[1].upper() == "AS":
                    stages.append(parts[2].lower())
            elif instruction == "RUN" and "--mount=" in value:
                errors.append(f"{label}: RUN --mount (BuildKit-only) is not portable")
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
    if not stages or stages[0] != BASE_STAGE:
        errors.append(f"environment/Dockerfile: the first stage is not the inline {BASE_STAGE} stage")
    if task_from != 1:
        errors.append(f"environment/Dockerfile: expected exactly one 'FROM {BASE_STAGE}' (the task image)")
    if not entrypoints or "/opt/cua/entrypoint.sh" not in entrypoints[-1]:
        errors.append("environment/Dockerfile: the image ENTRYPOINT is not /opt/cua/entrypoint.sh")
    return errors


def check_environment(task: Path) -> tuple[list[str], list[str]]:
    errors, warnings = [], []
    environment = task / "environment"
    for name in BASE_FILES:
        if not (environment / "cua-base" / name).is_file():
            errors.append(f"environment/cua-base/{name} missing (shared desktop files)")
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
        if path.name in JUNK_NAMES or path.name.startswith("._") or path.suffix == ".pyc":
            errors.append(f"environment/{relative}: macOS metadata or cache file")
        if not path.is_file() or "node_modules" in relative.parts:
            continue
        if lower in {"id_rsa", "id_ed25519", "credentials", "credentials.json"} or path.suffix.lower() in {".pem", ".key"}:
            warnings.append(f"environment/{relative}: credential-like file name (review)")
    return errors, warnings


def check_keys(task: Path) -> tuple[list[str], list[str]]:
    """Key-like strings are errors in the task's own files and warnings (to review) in the upstream code."""
    errors, warnings = [], []
    upstream = task / "environment" / "workspace"
    for path in task.rglob("*"):
        if not path.is_file() or path.stat().st_size > 2_000_000 or "node_modules" in path.parts:
            continue
        data = path.read_bytes()
        if b"\0" in data[:4096]:
            continue
        for pattern in KEY_PATTERNS:
            if pattern.search(data):
                message = f"{path.relative_to(task)}: key-like string ({pattern.pattern[:24]!r}...)"
                (warnings if inside(path, upstream) else errors).append(message)
    return errors, warnings


def check_gui_design(task: Path, config: dict) -> list[str]:
    errors = []
    environment = task / "environment"
    dockerfile = (environment / "Dockerfile").read_text() if (environment / "Dockerfile").is_file() else ""
    if "COPY tickets/ /opt/cua-ref/tickets/" not in dockerfile or "chown -R root:ref /opt/cua-ref/tickets" not in dockerfile:
        errors.append("environment/Dockerfile: does not install the support tickets for the ref user only")
    if config.get("agent", {}).get("user") != "desktop":
        errors.append("task.toml: [agent] user is not desktop")
    if config.get("verifier", {}).get("environment_mode") != "separate":
        errors.append("task.toml: [verifier] environment_mode is not separate")
    if config.get("environment", {}).get("network_mode") != "allowlist":
        errors.append("task.toml: [environment] network_mode is not allowlist")
    for step in config.get("steps", []):
        name = step.get("name", "")
        pages = sorted((environment / "tickets" / name).glob("*.png"))
        if not pages:
            errors.append(f"environment/tickets/{name}: no support-ticket pages")
        command = (step.get("healthcheck") or {}).get("command", "")
        if command != f"sh /opt/cua/step-start.sh {name}":
            errors.append(f"task.toml: step {name} healthcheck does not start the step ({command!r})")
        hooks = [hook.get("command", "") for hook in (step.get("verifier") or {}).get("collect", [])]
        if not any("cua_trajectory.py stop" in hook for hook in hooks):
            errors.append(f"task.toml: step {name} has no collect hook that stops the recorder")
        if len(hooks) < 2:
            errors.append(f"task.toml: step {name} has no hand-over collect hook")
    return errors


def check_scripts(task: Path) -> list[str]:
    errors = []
    environment = task / "environment"
    shells = [*sorted(environment.glob("*.sh")), *sorted((environment / "cua-base").glob("*.sh")),
              *sorted(task.glob("steps/*/solution/*.sh")), *sorted(task.glob("steps/*/tests/*.sh"))]
    if (environment / "workspace/run.sh").is_file():
        shells.append(environment / "workspace/run.sh")
    for path in shells:
        first = path.read_text(errors="replace").splitlines()[:1]
        shell = "bash" if first and "bash" in first[0] else "sh"
        executable = shutil.which(shell)
        if not executable:
            errors.append(f"cannot syntax-check {path.relative_to(task)}: {shell} unavailable")
            continue
        result = subprocess.run([executable, "-n", str(path)], text=True, capture_output=True)
        if result.returncode:
            errors.append(f"{path.relative_to(task)}: shell syntax error: {result.stderr.strip()}")
    pythons = [*sorted(environment.glob("*.py")), *sorted((environment / "cua-base").glob("*.py")),
               *sorted(task.glob("steps/*/tests/*.py"))]
    for path in pythons:
        try:
            compile(path.read_text(), str(path), "exec")
        except (SyntaxError, ValueError) as exc:
            errors.append(f"{path.relative_to(task)}: Python syntax error: {exc}")
    return errors


def nfc(path: Path, root: Path) -> str:
    """The path relative to root in Unicode NFC: macOS may hand back NFD file names (a few upstream asset names
    are not ASCII), the pack's manifests use NFC."""
    return unicodedata.normalize("NFC", path.relative_to(root).as_posix())


def tree_digest(directory: Path) -> str:
    """SHA-256 over every file (path and content) and directory of a task tree, to tie evidence to inputs."""
    digest = hashlib.sha256()
    for path in sorted(directory.rglob("*"), key=lambda p: Path(nfc(p, directory))):
        relative = nfc(path, directory)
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
    listed = set()
    for number, line in enumerate(manifest.read_text().splitlines(), 1):
        if not line.strip():
            continue
        match = re.fullmatch(r"([0-9a-fA-F]{64}) [ *](.+)", line)
        if not match:
            errors.append(f"SHA256SUMS:{number}: invalid entry")
            continue
        digest, name = match.groups()
        listed.add(name)
        target = root / name
        if Path(name).is_absolute() or not inside(target, root):
            errors.append(f"SHA256SUMS:{number}: path escapes the pack")
        elif not target.is_file():
            errors.append(f"SHA256SUMS: missing file {name}")
        elif hashlib.sha256(target.read_bytes()).hexdigest() != digest.lower():
            errors.append(f"SHA256SUMS: SHA256 mismatch for {name}")
    listed = {unicodedata.normalize("NFC", name) for name in listed}
    for path in root.rglob("*"):
        name = nfc(path, root)
        if path.is_file() and name != "SHA256SUMS" and name not in listed:
            errors.append(f"SHA256SUMS: file not listed: {name}")
    return errors


def validate_task(task: Path, native_task) -> dict:
    import tomllib
    item = {"task": task.name, "ready": False, "steps": [], "tree_sha256": tree_digest(task),
            "errors": [], "warnings": []}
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
    present = sorted(p.name for p in (task / "steps").iterdir() if p.is_dir()) if (task / "steps").is_dir() else []
    for name in sorted(set(present) - set(item["steps"])):
        errors.append(f"steps/{name}: directory not declared in task.toml")
    for path in task.rglob("*"):
        if path.name in JUNK_NAMES or path.name.startswith("._") or path.suffix == ".pyc":
            errors.append(f"{path.relative_to(task)}: macOS metadata or cache file")
        if path.is_symlink() and not inside(path, task):
            errors.append(f"{path.relative_to(task)}: symlink escapes the task")
    for path in [*task.glob("*compose*.y*ml"), *(task / "environment").glob("*compose*.y*ml")]:
        errors.append(f"{path.relative_to(task)}: task Compose files are forbidden")
    env_errors, env_warnings = check_environment(task)
    errors.extend(env_errors)
    item["warnings"].extend(env_warnings)
    errors.extend(check_dockerfile(task))
    errors.extend(check_gui_design(task, config))
    errors.extend(check_scripts(task))
    key_errors, key_warnings = check_keys(task)
    errors.extend(key_errors)
    item["warnings"].extend(key_warnings)
    if native_task is not None:
        try:
            native_task(task)
            if not native_task.is_valid_dir(task):
                errors.append("Harbor Task.is_valid_dir rejected the task")
        except Exception as exc:  # noqa: BLE001
            errors.append(f"Harbor task parser rejected task: {type(exc).__name__}: {exc}")
    item["ready"] = not errors
    return item


def validate_pack(root: Path, harbor: bool = False) -> dict:
    root = root.resolve()
    report = {"pack": root.name, "status": "failed", "ready": 0, "total": 0, "ready_summary": "0/0",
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
        expected = [t["id"] if isinstance(t, dict) else t
                    for t in json.loads((root / "MANIFEST.json").read_text()).get("tasks", [])]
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
