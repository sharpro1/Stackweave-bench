# Full-stack CUA benchmark seed

Research context and the proposed dataset/evaluation roadmap are documented in
[the CUA + SWE research report](CUA-SWE-RESEARCH-REPORT.md). The implementation
status below describes the current seed, not the planned multi-stage benchmark.

The normative task-construction workflow is now recorded in
[CUA-SWE Task Construction Playbook](CUA-SWE-TASK-CONSTRUCTION-PLAYBOOK.md).
New continuous-evolution tasks should follow that playbook and record its
workflow version in task metadata.

`examples/harbor/tasks/cua-fullstack-taskboard` is the first vertical slice for
evaluating a computer-use agent as a full-stack engineer. It follows the Harbor
task layout already used in this repository: `task.toml`, `instruction.md`, an
isolated desktop environment, a solution control, and a verifier that writes a
binary reward.

The task starts with a deliberately incomplete Taskboard application. The agent
must use the visible VS Code workspace, a graphical terminal, Chromium, the
loopback HTTP API, and the SQLite database in one continuous session. The change
adds `low`/`medium`/`high` task priority, an idempotent schema migration, API
validation/filtering/update behavior, a browser selector/filter/badge, and a CLI
filter. The verifier then runs a clean-copy service and checks both fail-to-pass
feature behavior and pass-to-pass regressions: health, seed rows, create without
priority, done-only PATCH, persistence, and CLI output.

The machine-readable permission contract is in `permissions.json` and the
workspace-facing summary is `environment/workspace/ACCESS.md`. The runtime is
loopback-only and the task image does not receive credentials or external
network access. `environment/runtime-contract.yaml` is evaluator-owned metadata;
it is not copied into the agent workspace.

The initial suite is intentionally small. Future tasks should keep the same
contract while varying the application stack, seeded state, and controlled
regression checks. Each task should have a no-op control, an oracle control, and
hidden tests on a pristine copy before it is admitted to a release.

## Local validation

From `ab-eva-cua/`, with a desktop base image available:

```sh
export CUA_HARBOR_BASE_IMAGE=cua-local:agent
harbor run -p examples/harbor/tasks/cua-fullstack-taskboard \
  -o jobs/fullstack-oracle -a oracle -n 1 -k 1 --delete -y
harbor run -p examples/harbor/tasks/cua-fullstack-taskboard \
  -o jobs/fullstack-nop -a nop -n 1 -k 1 --delete -y
```

The expected rewards are `1.0` for the oracle and `0.0` for the no-op. The
source-only verifier also supports `TASKBOARD_SOURCE=/path/to/workspace` for
fast iteration outside Docker.

Validation completed on 2026-11-09 (Asia/Shanghai) with Harbor 0.24.0 and
`cua-local:agent`: the taskboard Docker image built successfully; Harbor oracle
returned reward `1.0` with zero exceptions; Harbor no-op returned reward `0.0`
with zero exceptions. The recorded result files were
`/tmp/cua-taskboard-harbor/2026-11-09__15-34-19/result.json` and
`/tmp/cua-taskboard-nop/2026-11-09__15-35-09/result.json`.
