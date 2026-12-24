#!/usr/bin/env python3
"""Summarize complete multi-step Harbor trials without trusting aggregate reward.

Harbor 0.24 records StepResult entries in trial/result.json and moves each
verifier's outputs to trial/steps/<step_name>/verifier/. Its aggregate ``final``
reward can describe an early-aborted step, so this tool checks the task's full
declared sequence and cross-checks archived binary rewards before scoring.

These are artifact/product scores. Tool compliance is intentionally unknown.
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from statistics import mean
from typing import Any

try:
    import tomllib
except ImportError:  # Python 3.10 containers may install tomli.
    try:
        import tomli as tomllib
    except ImportError:
        raise SystemExit("Use Python 3.11+ (the Harbor Python or verifier container), or install tomli.")


TASKS = Path(__file__).resolve().parents[1] / "tasks"
DEFAULT_TASKS = ["cua-evo-taskboard-priority-001", "cua-evo-inventory-001"]


def read_json(path: Path) -> Any:
    with path.open(encoding="utf-8") as stream:
        return json.load(stream)


def binary(value: Any) -> bool:
    return type(value) in (int, float) and math.isfinite(value) and value in (0, 1)


def rewards(value: Any, label: str, errors: list[str]) -> dict[str, int] | None:
    if not isinstance(value, dict) or "reward" not in value:
        errors.append(f"{label}: missing reward mapping/key")
        return None
    invalid = [key for key, score in value.items() if not binary(score)]
    if invalid:
        errors.append(f"{label}: non-binary reward(s): {invalid}")
        return None
    return {key: int(score) for key, score in value.items()}


def archived_rewards(directory: Path, errors: list[str]) -> dict[str, int] | None:
    """Use Harbor's JSON-first precedence and also reject contradictory files."""
    json_path, text_path = directory / "reward.json", directory / "reward.txt"
    parsed_json = parsed_text = None
    if json_path.is_file():
        try:
            parsed_json = rewards(read_json(json_path), str(json_path), errors)
        except (OSError, ValueError) as exc:
            errors.append(f"{json_path}: {exc}")
    if text_path.is_file():
        try:
            score = float(text_path.read_text().strip())
            if not binary(score):
                raise ValueError(f"non-binary reward {score!r}")
            parsed_text = {"reward": int(score)}
        except (OSError, ValueError) as exc:
            errors.append(f"{text_path}: {exc}")
    if not json_path.is_file() and not text_path.is_file():
        errors.append(f"{directory}: archived reward missing")
    if parsed_json and parsed_text and parsed_json["reward"] != parsed_text["reward"]:
        errors.append(f"{directory}: reward.json/reward.txt disagree")
    return parsed_json if json_path.is_file() else parsed_text


def timing_complete(value: Any) -> bool:
    return isinstance(value, dict) and bool(value.get("started_at")) and bool(value.get("finished_at"))


def summarize_trial(path: Path, data: dict[str, Any], expected: list[str]) -> dict[str, Any]:
    errors: list[str] = []
    raw_steps = data.get("step_results")
    steps = raw_steps if isinstance(raw_steps, list) else []
    if not isinstance(raw_steps, list):
        errors.append("step_results is missing or is not a list")
    observed = [step.get("step_name") if isinstance(step, dict) else None for step in steps]
    if observed != expected:
        errors.append(f"expected ordered steps {expected}, observed {observed}")
    missing = [name for name in expected if name not in observed]
    unexpected = [name for name in observed if name not in expected]
    duplicate = sorted({str(name) for name in observed if observed.count(name) > 1})
    per_step = []
    for name in expected:
        matching = [step for step in steps if isinstance(step, dict) and step.get("step_name") == name]
        step_errors: list[str] = []
        step = matching[0] if len(matching) == 1 else {}
        if len(matching) != 1:
            step_errors.append(f"expected exactly one StepResult, found {len(matching)}")
        complete = timing_complete(step.get("agent_execution")) and timing_complete(step.get("verifier"))
        if not complete:
            step_errors.append("agent/verifier execution timestamps are incomplete")
        verifier_result = step.get("verifier_result")
        result_rewards = rewards(
            verifier_result.get("rewards") if isinstance(verifier_result, dict) else None,
            "StepResult.verifier_result.rewards", step_errors,
        )
        archive = archived_rewards(path.parent / "steps" / name / "verifier", step_errors)
        if result_rewards is not None and archive is not None and result_rewards != archive:
            step_errors.append("StepResult rewards disagree with archived verifier rewards")
        per_step.append({
            "step_name": name,
            "executed": complete and len(matching) == 1,
            "score": result_rewards.get("reward") if result_rewards else None,
            "evidence_valid": not step_errors,
            "exception_info": step.get("exception_info"),
            "errors": step_errors,
        })
    all_executed = observed == expected and all(step["executed"] for step in per_step)
    all_evidence_valid = not errors and all(step["evidence_valid"] for step in per_step)
    finished = bool(data.get("finished_at"))
    if not finished:
        errors.append("trial has no finished_at")
    trial_exception = data.get("exception_info")
    strict = int(
        finished and not trial_exception and all_executed and all_evidence_valid
        and all(step["score"] == 1 and not step["exception_info"] for step in per_step)
    )
    # A stage may have failed earlier and been repaired later; the final stage
    # is required to carry the cumulative contract for this product-only metric.
    delivery = int(
        finished and not trial_exception and all_executed and all_evidence_valid
        and per_step[-1]["score"] == 1 and not per_step[-1]["exception_info"]
    )
    return {
        "task_name": data.get("task_name"),
        "trial_name": data.get("trial_name"),
        "result_path": str(path),
        "scope": "artifact_product_only",
        "tool_compliance": None,
        "strict": strict,
        "delivery": delivery,
        "planned_steps": expected,
        "observed_steps": observed,
        "all_planned_steps_executed": all_executed,
        "missing_steps": missing,
        "unexpected_steps": unexpected,
        "duplicate_steps": duplicate,
        "steps": per_step,
        "errors": errors,
        "trial_exception": trial_exception,
        "harbor_aggregate_reward_ignored": data.get("verifier_result"),
    }


def build_summary(job_dirs: list[Path], task_dirs: list[Path]) -> dict[str, Any]:
    definitions: dict[str, list[str]] = {}
    for task in task_dirs:
        with (task / "task.toml").open("rb") as stream:
            config = tomllib.load(stream)
        expected = [step["name"] for step in config.get("steps", [])]
        if not expected or len(set(expected)) != len(expected):
            raise ValueError(f"{task}: declared [[steps]] must be non-empty and uniquely named")
        if task.name in definitions:
            raise ValueError(f"duplicate task directory name: {task.name}")
        definitions[task.name] = expected
    files: set[Path] = set()
    for directory in job_dirs:
        if not directory.is_dir():
            raise ValueError(f"job directory does not exist: {directory}")
        for name in ("result.json", "results.json"):
            files.update(path.resolve() for path in directory.rglob(name))
    trials, ignored, read_errors = [], [], []
    for path in sorted(files):
        try:
            data = read_json(path)
        except (OSError, ValueError) as exc:
            read_errors.append({"path": str(path), "error": str(exc)})
            continue
        if not isinstance(data, dict) or "task_name" not in data:
            continue  # Job aggregate result, not TrialResult.
        task_name = data.get("task_name")
        if task_name not in definitions:
            ignored.append(str(path))
            continue
        trials.append(summarize_trial(path, data, definitions[task_name]))
    by_task = {}
    for name, expected in definitions.items():
        selected = [trial for trial in trials if trial["task_name"] == name]
        by_task[name] = {
            "planned_steps": expected,
            "trial_count": len(selected),
            "strict_rate": mean(t["strict"] for t in selected) if selected else None,
            "delivery_rate": mean(t["delivery"] for t in selected) if selected else None,
            "missing_all_trials": not selected,
        }
    integrity_ok = not read_errors and bool(trials) and all(
        not t["errors"] and all(s["evidence_valid"] for s in t["steps"]) for t in trials
    ) and all(group["trial_count"] for group in by_task.values())
    return {
        "schema_version": "evolution-summary-v1",
        "harbor_schema": "0.24 TrialResult / StepResult",
        "scope": "artifact_product_only",
        "tool_compliance": None,
        "compliance_adjusted_metrics": None,
        "note": "strict/delivery describe artifacts only; final step must implement cumulative acceptance. No tool compliance is inferred.",
        "integrity_ok": integrity_ok,
        "by_task": by_task,
        "trials": trials,
        "ignored_trial_results": ignored,
        "read_errors": read_errors,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("job_dirs", type=Path, nargs="+")
    parser.add_argument("--task", type=Path, action="append", dest="tasks", help="task directory; repeat for several tasks (default: the two four-step pilots, if present)")
    parser.add_argument("--output", type=Path, help="write JSON here as well as stdout")
    args = parser.parse_args()
    try:
        tasks = args.tasks or [TASKS / name for name in DEFAULT_TASKS]
        if not args.tasks and not all(task.is_dir() for task in tasks):
            parser.error("the default pilot tasks are not in examples/harbor/tasks; pass --task TASK_DIR")
        result = build_summary(args.job_dirs, tasks)
    except (OSError, ValueError, KeyError) as exc:
        parser.error(str(exc))
    output = json.dumps(result, indent=2, ensure_ascii=False)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(output + "\n", encoding="utf-8")
    print(output)
    return 0 if result["integrity_ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
