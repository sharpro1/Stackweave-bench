#!/usr/bin/env python3
"""Run four-step oracle/no-op admission controls on disposable source workspaces.

This is a fast local/product check, not a replacement for a real Harbor trial.
Step verifiers must read TASKBOARD_SOURCE. Oracle/setup scripts must honor
WORKSPACE, TASKBOARD_DB and EVO_LOCAL=1 (no desktop/live-service restart).
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

try:
    import tomllib
except ImportError:
    try:
        import tomli as tomllib
    except ImportError:
        raise SystemExit("Use Python 3.11+ (the Harbor Python or verifier container), or install tomli.")


def execute(command: list[str], cwd: Path, env: dict[str, str], timeout: float, log: Path) -> dict[str, Any]:
    """Bound commands and kill their process groups, including leaked children."""
    started = time.monotonic()
    timed_out = False
    with log.open("wb") as stream:
        process = subprocess.Popen(command, cwd=cwd, env=env, stdout=stream, stderr=subprocess.STDOUT, start_new_session=True)
        try:
            returncode = process.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            timed_out = True
            returncode = None
        finally:
            try:
                os.killpg(process.pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
            try:
                process.wait(timeout=2)
            except subprocess.TimeoutExpired:
                pass
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            process.wait()
    return {
        "command": command, "returncode": returncode,
        "timed_out": timed_out, "elapsed_sec": round(time.monotonic() - started, 3),
        "log": str(log),
    }


def environment(workspace: Path, step_dir: Path, index: int, report_dir: Path) -> dict[str, str]:
    env = os.environ.copy()
    env.update({
        "EVO_LOCAL": "1", "WORKSPACE": str(workspace),
        "TASKBOARD_SOURCE": str(workspace),
        "TASKBOARD_DB": str(workspace / "data" / "tasks.db"),
        "EVO_STAGE": str(index), "EVO_STEP_NAME": step_dir.name,
        "EVO_REPORT_DIR": str(report_dir), "PYTHONUNBUFFERED": "1",
    })
    return env


def failure_details(log: Path) -> tuple[str | None, str | None]:
    text = log.read_text(encoding="utf-8", errors="replace")
    infrastructure = re.search(
        r"(?:ModuleNotFoundError|ImportError|SyntaxError|IndentationError):[^\n]*|"
        r"Executable doesn't exist[^\n]*|Host system is missing dependencies[^\n]*|"
        r"Cannot find module[^\n]*|browserType\.launch:[^\n]*",
        text,
    )
    contract = re.findall(r"(?:\[FAIL\]\s*|AssertionError:\s*)([^\n]+)", text)
    return (infrastructure.group(0) if infrastructure else None, contract[-1] if contract else None)


def browser_preflight(python: str, output: Path, timeout: float) -> dict[str, Any]:
    code = """import os, shutil
from playwright.sync_api import sync_playwright
executable = os.environ.get('CHROMIUM_PATH') or shutil.which('chromium') or shutil.which('chromium-browser')
with sync_playwright() as driver:
    options = {'headless': True, 'args': ['--no-sandbox']}
    if executable: options['executable_path'] = executable
    browser = driver.chromium.launch(**options)
    page = browser.new_page()
    page.set_content('<button>Preflight</button>')
    page.get_by_role('button', name='Preflight').click()
    print('PLAYWRIGHT_PREFLIGHT_OK', browser.version, executable)
    browser.close()
"""
    return execute([python, "-c", code], output, os.environ.copy(), min(timeout, 60), output / "browser-preflight.log")


def validate(task: Path, output: Path, modes: list[str], timeout: float, python: str, nop_fresh: bool) -> dict[str, Any]:
    with (task / "task.toml").open("rb") as stream:
        config = tomllib.load(stream)
    steps = config.get("steps", [])
    names = [step["name"] for step in steps]
    if len(names) != 4 or len(set(names)) != 4:
        raise ValueError("task.toml must declare exactly four unique steps")
    seed = task / "environment" / "workspace"
    if not seed.is_dir():
        raise ValueError(f"missing seed workspace: {seed}")
    result: dict[str, Any] = {
        "schema_version": "evolution-local-validation-v1",
        "task": str(task), "task_name": task.name,
        "started_at": datetime.now(timezone.utc).isoformat(),
        "scope": "artifact_product_only", "tool_compliance": None,
        "planned_steps": names,
        "nop_state_policy": "fresh_seed_each_stage" if nop_fresh else "continuous_workspace",
        "controls": [],
        "note": "Source controls use EVO_LOCAL=1; this does not validate Docker, Harbor artifact transfer, desktop/session continuity or tool compliance.",
    }
    output.mkdir(parents=True, exist_ok=True)
    result["preflight"] = browser_preflight(python, output, timeout)
    if result["preflight"]["returncode"] != 0:
        result["infrastructure_ok"] = False
        result["passed"] = False
        result["errors"] = ["Playwright/Chromium preflight failed; no controls were scored"]
        result["finished_at"] = datetime.now(timezone.utc).isoformat()
        (output / "result.json").write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        return result
    result["infrastructure_ok"] = True
    with tempfile.TemporaryDirectory(prefix=f"{task.name}-controls-") as temporary:
        temporary_root = Path(temporary)
        for mode in modes:
            control: dict[str, Any] = {"mode": mode, "expected_score": int(mode == "oracle"), "steps": []}
            workspace = temporary_root / mode / "workspace"
            shutil.copytree(seed, workspace)
            for index, step in enumerate(steps, 1):
                step_dir = task / "steps" / step["name"]
                record: dict[str, Any] = {"step_name": step["name"], "stage": index, "errors": []}
                report_dir = output / mode / step["name"]
                report_dir.mkdir(parents=True, exist_ok=True)
                if mode == "nop" and nop_fresh and index > 1:
                    shutil.rmtree(workspace)
                    shutil.copytree(seed, workspace)
                env = environment(workspace, step_dir, index, report_dir)
                workdir = step_dir / "workdir"
                if workdir.is_dir():
                    shutil.copytree(workdir, workspace, dirs_exist_ok=True)
                    setup = workspace / "setup.sh"
                    if (workdir / "setup.sh").is_file():
                        record["setup"] = execute(["/bin/sh", str(setup)], workspace, env, timeout, report_dir / "setup.log")
                        if record["setup"]["returncode"] != 0:
                            record["errors"].append("setup failed")
                if mode == "oracle" and not record["errors"]:
                    solve = step_dir / "solution" / "solve.sh"
                    if not solve.is_file():
                        record["errors"].append(f"missing oracle: {solve}")
                    else:
                        record["oracle"] = execute(["/bin/sh", str(solve)], workspace, env, timeout, report_dir / "oracle.log")
                        if record["oracle"]["returncode"] != 0:
                            record["errors"].append("oracle failed")
                verifier = step_dir / "tests" / "verify.py"
                if not verifier.is_file():
                    record["errors"].append(f"missing source verifier: {verifier}")
                elif not record["errors"]:
                    # The verifier may create its own clean-copy fixtures. An
                    # extra snapshot prevents it from modifying the next stage.
                    snapshot = temporary_root / mode / f"verify-{index}" / "workspace"
                    shutil.copytree(workspace, snapshot)
                    verifier_env = environment(snapshot, step_dir, index, report_dir)
                    record["verifier"] = execute([python, str(verifier)], snapshot, verifier_env, timeout, report_dir / "verifier.log")
                    record["score"] = int(record["verifier"]["returncode"] == 0)
                    infrastructure, contract = failure_details(report_dir / "verifier.log")
                    record["contract_failure"] = contract
                    record["infrastructure_error"] = infrastructure
                    if infrastructure:
                        record["score"] = None
                        record["errors"].append("verifier infrastructure error: " + infrastructure)
                        result["infrastructure_ok"] = False
                    if record["verifier"]["timed_out"]:
                        record["errors"].append("verifier timed out")
                    if record["score"] != control["expected_score"]:
                        record["errors"].append(f"expected score {control['expected_score']}, observed {record['score']}")
                    if mode == "nop" and record["verifier"]["returncode"] not in (0, 1):
                        record["errors"].append("no-op verifier failed with infrastructure/non-contract exit code")
                    if mode == "nop" and record["score"] == 0 and not contract:
                        record["errors"].append("no-op failure lacks a concrete [FAIL]/AssertionError contract message")
                record["passed"] = not record["errors"] and "score" in record
                control["steps"].append(record)
            control["passed"] = len(control["steps"]) == 4 and all(step["passed"] for step in control["steps"])
            result["controls"].append(control)
    result["finished_at"] = datetime.now(timezone.utc).isoformat()
    result["passed"] = all(control["passed"] for control in result["controls"])
    (output / "result.json").write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task", type=Path)
    parser.add_argument("--output", type=Path, required=True, help="retained logs/result.json directory outside the task")
    parser.add_argument("--mode", choices=("oracle", "nop", "both"), default="both")
    parser.add_argument("--timeout", type=float, default=180.0, help="per setup/oracle/verifier timeout")
    parser.add_argument("--python", default=sys.executable, help="Python executable with Playwright for source verifiers")
    parser.add_argument("--nop-fresh", action="store_true", help="restart no-op from seed for each stage; diagnostic mode")
    args = parser.parse_args()
    task, output = args.task.resolve(), args.output.resolve()
    if output == task or task in output.parents:
        parser.error("--output must be outside the task directory")
    if args.timeout <= 0:
        parser.error("--timeout must be positive")
    try:
        result = validate(task, output, ["oracle", "nop"] if args.mode == "both" else [args.mode], args.timeout, args.python, args.nop_fresh)
    except (OSError, ValueError, KeyError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
