# CUA-StackWeave dataset (2026-12-23)

This folder documents the strong-GUI multi-stage task dataset shipped with CUA-StackWeave Bench.

## What is in this repository

- `tasks/<task>/` — a browsable extract of every task's definition and results: `harbor_task/README.md`,
  `STATUS.md`, `task.toml`, `task_spec.json`, each stage's `instruction.md`, and `trajectories/summary.json`,
  `controls.json`, `trials.csv`. The README below describes these files in detail.
- `CHECKSUMS.sha256` — SHA-256 of every file attached to the dataset release.
- **Cost note (2026-12-24):** all API costs in this dataset (DeepSeek build cost and Codex evaluation cost) are stated
  at 30 % of list / gateway price. The `summary.json` and `trials.csv` files under `tasks/` and the release assets were
  rebuilt with the discounted costs; the list-price totals were $118.16 build + $3,262.01 Codex. See the Cost section
  of the README below.

## Full dataset download (GitHub Release)

The complete dataset is 5.5 GB (202,538 files): the runnable Harbor tasks (including the Docker build contexts
`environment/` and per-stage verifiers `steps/`) and the full Codex trajectories (rollouts, transcripts, CUA event
streams, verifier reports). It is too large for a git repository, so it is attached to the GitHub Release
[`dataset-2026-12-23`](https://github.com/sharpro1/Stackweave-bench/releases/tag/dataset-2026-12-23) as assets:

| Asset | Size | Content |
| --- | ---: | --- |
| `cuasw_all_tasks_2026-12-23.tar.gz.001` | 1,400,000,000 B | first part of the dataset tarball |
| `cuasw_all_tasks_2026-12-23.tar.gz.002` | 1,376,697,993 B | second part of the dataset tarball |
| `cuasw_all_tasks_2026-12-23.tar.gz.sha256` | 100 B | SHA-256 of the reassembled tarball |
| `cuasw_all_tasks_2026-12-23.MANIFEST.sha256` | 41 MB | SHA-256 of every file in the extracted tree |
| `README.md` | 55 KB | the dataset README reproduced below (cost snapshot 2026-12-24, 30 % pricing) |

Each part is below GitHub's 2 GiB per-asset limit. Reassemble, verify and extract:

```sh
cat cuasw_all_tasks_2026-12-23.tar.gz.001 cuasw_all_tasks_2026-12-23.tar.gz.002 > cuasw_all_tasks_2026-12-23.tar.gz
echo "75007bd514325e50acd3b0558402b4ead0ef50aa58907d76af742fe51946ac02  cuasw_all_tasks_2026-12-23.tar.gz" | sha256sum -c -
tar -xzf cuasw_all_tasks_2026-12-23.tar.gz
cd cuasw_all_tasks_2026-12-23 && sha256sum -c ../cuasw_all_tasks_2026-12-23.MANIFEST.sha256
```

Or with `gh`:

```sh
gh release download dataset-2026-12-23 -R sharpro1/Stackweave-bench -D cuasw_dataset
```
# CUA-StackWeave: strong-GUI multi-stage Harbor tasks, Codex trajectories and evaluation results

Package date: 2026-12-23. Cost snapshot 2026-12-24: all API costs (build and Codex evaluation) are stated at 30 % of
list / gateway price (see the Cost section).

This package holds the 27 strong-GUI tasks with a frozen Harbor task on the build hosts at packaging time, built in
the CUA-StackWeave ("cua+SWE") round, in [Harbor](https://github.com/laude-institute/harbor) format, together with
the full trajectories of every Codex evaluation trial we ran on them. Twenty-two are completed (one of them,
`cuagui-zerobyte-001`, is a superseded revision shipped next to its hardened successor) and five were abandoned for
missing the scope floor (their frozen task is kept for the record, see Status and "Known issues"). Each task wraps a real open-source web application in a desktop-only container: the
agent logs in as `desktop`, can only look at the screen and type/click through `python3 /opt/cua/gui.py`, reads the
requirements from rendered "Support ticket" PNGs (owned by the read-only `ref` user, shown in a desktop window) and
must change the application's source in `/home/desktop/workspace` and deploy it with `appctl`. Every task is a chain
of 3 or 4 stages on the same evolving container (no reset between stages); the user data, the browser session and the
code carry over, and the later stages re-check the earlier ones. A separate verifier container grades each stage
independently of the agent's own tests.

Of the 27 tasks, 25 are 2D web-application tasks named `cuagui-<app>-001`, built in three parallel rounds on three
build hosts (`main`: 12 tasks, `p3`: 12, `p4`: 3), and 2 are WebGL/Three.js desktop tasks named `cuagui3d-...-002`
(both built on `main`). The tasks were authored by DeepSeek V4.1 Flash builder agents running in the Claude Code
harness on the three hosts; the evaluation agent is Codex (OpenAI GPT-6.2-astra). The package was assembled on a Mac
from the staging area `/data/cuasw_delivery/` on each host.

## Layout

```
README.md                              this file
<task>/                                one folder per task (27), each with exactly two folders:
  harbor_task/                         the Harbor task as the trials ran it:
                                         task.toml            task definition, [[steps]], timeouts, resources
                                         task_spec.json       provenance, stages, environment, evaluation (not in aliasvault, ketcher, the two 3D tasks)
                                         README.md            task documentation (Chinese, by the builder)
                                         STATUS.md            build log and decision record (Chinese; shipped where the builder kept one)
                                         steps/<stage>/       instruction.md, tests/ (verifier), solution/ (reference solution: solve.sh, files/, after.sh ...)
                                         environment/         Dockerfile, agent image build context, seed data, tickets, gui/appctl helpers, S0 workspace
                                         tests/               task-level verifier files where present
                                       (harbor_task/ is everything except the builders' authoring/ notes, __pycache__, *.pyc, .bak and editor junk)
  trajectories/
    summary.json                       per-task machine-readable summary: meta, every run, every control trial (see below)
    controls.json                      oracle / nop control trials (all of them, including jobs stored outside the task's jobs dir)
    trials.csv                         one row per Codex trial (only when the task has Codex trials)
    codex_gpt-6.2-astra/run-<n>/       one Harbor trial per directory:
                                         config.json, lock.json, result.json, trial.log
                                         steps/<stage>/agent/trajectory.json    per-stage trajectory (steps, tool calls, token/cost totals)
                                         steps/<stage>/agent/codex.txt          Codex CLI transcript
                                         steps/<stage>/agent/sessions/YYYY/MM/DD/rollout-*.jsonl   raw Codex rollout(s)
                                         steps/<stage>/agent/cua/trajectory/<stage>/{input-events.jsonl,windows.jsonl,segment.json}   CUA driver events
                                         steps/<stage>/verifier/{reward.json,report.json,check.txt,test-stdout.txt,...}   stage grading output
```

Inside a trial, `steps/<stage>/agent/` and `steps/<stage>/verifier/` are what Harbor wrote for that stage; `cua/trajectory`
holds the desktop-gateway event streams. Empty log files are omitted, and the following are **not** shipped (they stay
on the hosts under `/data/cuasw/jobs/`): `artifacts/` (the submitted workspace), `cua/frames/`, `video.mp4`, `images/`,
`setup/`, verifier `shots/`/`screenshots/` and any verifier file larger than 8 MB. Four tasks (`cuagui-memos-001`,
`cuagui-aliasvault-001`, `cuagui-borgui-001`, `cuagui-nowen-001`) have no Codex trial, so their `trajectories/`
folder holds only `summary.json` and `controls.json`.

Fields of `trajectories/summary.json`:

- `meta`: `harbor_task_bytes`, `harbor_task_files`, `domain`, `provenance` (repo, license, baseline commit and date,
  chain key), `spec_stages` (per stage: title, source type, upstream refs, number of new requirements), `steps`,
  `workflow_version` (`cua-stackweave-v0.1` or the older `gui-demo-v0.1`), `multi_step_reward_strategy`, `cpus`,
  `memory_mb`, `agent_timeout_sec`, `verifier_timeout_sec`, `marks`, `n_runs`.
- `runs[]`: `run`, `job`, `trial_name`, `started_at`, `finished_at`, `duration_min`, `exception`, `final_reward`,
  `valid`, `cost_usd` (Harbor's `agent_result.cost_usd`, gateway price × 0.3), `n_input_tokens`, `n_cache_tokens`,
  `n_output_tokens`, `steps[]` (per stage: `name`, `reward`, `cost_usd`, tokens, timestamps, `duration_min`,
  `exception`, `checks_total`, `checks_passed`, `dimensions` (F,R,D,O,U,H,G), `failed_checks[]`, `trajectory`
  (step / agent-step / tool-call counts and the `final_metrics` from `trajectory.json`), `n_tool_calls`,
  `n_gui_calls` (tool calls whose command contains `gui.py`, counted from the shipped `trajectory.json`)),
  `package_files`, `package_bytes`, `package_stages`.
- `controls[]`: `job`, `role` (`oracle` or `nop`), `trials[]` (`trial_name`, `started_at`, `finished_at`,
  `exception`, `final_reward`, `rewards`, `steps`, `cost_usd`).
- `other_jobs[]`: jobs in the task's job directory that were neither codex nor oracle/nop trial jobs (probe, review or
  calibration runs).

`trials.csv` columns: `task, run, job, trial_name, agent, model, reasoning_effort, started_at, finished_at,
duration_min, stages, stage_rewards, final_reward, valid, exception, cost_usd, input_tokens, cache_tokens,
output_tokens, traj_steps, tool_calls, gui_calls, stage_costs, stage_checks_passed, stage_exceptions`.

## Tasks

"Runs" is the number of staged Codex trials, with the number that reached final reward 1 in parentheses. "Status" is
the builder's mark at packaging time: **done** (FINAL_DONE and probe runs), **abandoned** (did not meet the operator's
scope floor of more than 300 changed source lines per stage), **superseded** (kept for the record, replaced by a
hardened `-002`).

| Task | Host | Domain | Upstream (license; baseline) | Stages | Workflow | Runs | Status |
|---|---|---|---|---|---:|---|
| `cuagui-databasement-001` | main | Devops / database backups | David-Crty/databasement (MIT; b2fbe0eb, 2026-09-27) | 4 | cua-stackweave | 2 (0) | done, review round |
| `cuagui-datasette-001` | main | Data exploration | simonw/datasette (Apache-2.0; 302f60aa, 2026-12-01) | 3 | cua-stackweave | 2 (0) | done, partial |
| `cuagui-excalidraw-001` | main | Whiteboard / drawing | excalidraw/excalidraw (MIT; f4e5226a, 2026-11-27) | 4 | gui-demo | 1 (0) | abandoned (scope) |
| `cuagui-homebox-001` | main | Home inventory | sysadminsmedia/homebox (AGPL-3.0; 9e32c7cd, 2026-03-19) | 3 | gui-demo | 5 (1) | done, passed; hardened as -002 |
| `cuagui-ketcher-001` | main | Chemistry structure editor | epam/ketcher (Apache-2.0; adda6140, 2026-12-01) | 4 | gui-demo | 1 (0) | abandoned (scope) |
| `cuagui-leafwiki-001` | main | Wiki / knowledge base | perber/leafwiki (MIT; 913d2dad, 2026-01-04) | 4 | gui-demo | 3 (0) | done, partial |
| `cuagui-superproductivity-001` | main | To-do / time management | super-productivity/super-productivity (MIT; 1e6153ab, 2026-11-01) | 4 | gui-demo | 1 (0) | done |
| `cuagui-uptimekuma-001` | main | Service monitoring | louislam/uptime-kuma (MIT; 531748df, 2026-01-03) | 3 | gui-demo | 1 (0 valid) | abandoned (scope) |
| `cuagui-wealthfolio-001` | main | Investing / wealth tracking | wealthfolio/wealthfolio (AGPL-3.0; 0bbc1a33, 2026-08-20) | 3 | gui-demo | 1 (0) | done |
| `cuagui-zerobyte-001` | main | Devops / backups | nicotsx/zerobyte (AGPL-3.0; ca8248b2, 2026-02-18) | 4 | cua-stackweave | 3 (1) | passed; superseded by -002 (scope) |
| `cuagui3d-floodplain-002` | main | 3D / WebGL terrain sandbox | floodplain-terrain-response-3d (own app; Svelte 5 + Three.js) | 3 | gui-demo | 3 (1) | done, passed |
| `cuagui3d-warehouse-002` | main | 3D / WebGL warehouse fleet | warehouse-robot-fleet-3d (own app; React 19 + Three.js) | 3 | gui-demo | 2 (1) | done, passed |
| `cuagui-activepieces-001` | p3 | Workflow automation | activepieces/activepieces (MIT, EE excluded; 40fff16c, 2026-11-10) | 3 | cua-stackweave | 2 (0) | done |
| `cuagui-actual-001` | p3 | Personal finance | actualbudget/actual (MIT; 6ac3ce47, 2026-12-02) | 3 | cua-stackweave | 2 (0) | done |
| `cuagui-baserow-001` | p3 | No-code database | baserow/baserow (MIT core only; 718b210f, 2026-08-11) | 3 | cua-stackweave | 2 (0) | done |
| `cuagui-blockbench-001` | p3 | 3D model editor | JannisX11/blockbench (GPL-3.0; 294ea24e, 2026-01-29) | 3 | cua-stackweave | 2 (1) | done, passed |
| `cuagui-gitea-001` | p3 | Code hosting / releases | go-gitea/gitea (MIT; 6bb6ce67, 2026-08-22) | 3 | cua-stackweave | 2 (0) | done, partial |
| `cuagui-homebox-002` | p3 | Home inventory | sysadminsmedia/homebox (AGPL-3.0; 9e32c7cd, 2026-03-19) | 3 | gui-demo | 1 (1) | done, passed |
| `cuagui-inventree-001` | p3 | Inventory / manufacturing | inventree/InvenTree (MIT; 6c5cb291, 2026-11-21) | 4 | cua-stackweave | 2 (0) | done |
| `cuagui-lychee-001` | p3 | Photo library | LycheeOrg/Lychee (MIT; ef9339ba, 2026-11-19) | 3 | gui-demo | 1 (0) | done |
| `cuagui-mealie-001` | p3 | Recipes / meal planning | mealie-recipes/mealie (AGPL-3.0-only; 00c2b6b4, 2026-10-16) | 3 | gui-demo | 2 (0) | done |
| `cuagui-memos-001` | p3 | Notes | usememos/memos (MIT; d7751602, 2026-10-11) | 4 | cua-stackweave | 0 | abandoned (scope) |
| `cuagui-superset-001` | p3 | BI / dashboards | apache/superset (Apache-2.0; da9f4216, 2026-06) | 4 | gui-demo | 2 (0) | done |
| `cuagui-zerobyte-002` | p3 | Devops / backups | nicotsx/zerobyte (AGPL-3.0; ca8248b2, 2026-02-18) | 4 | cua-stackweave | 2 (0) | done; scope open (S1 291 lines) |
| `cuagui-aliasvault-001` | p4 | Password manager | aliasvault/aliasvault (AGPL-3.0; 7e7cd6f3, 2026-11-19) | 3 | cua-stackweave | 0 | done; packaging-day build |
| `cuagui-borgui-001` | p4 | Borg backup UI | karanhudia/borg-ui (AGPL-3.0; 3394aa05, 2026-09-17) | 4 | cua-stackweave | 0 | done; packaging-day build |
| `cuagui-nowen-001` | p4 | Notes / tasks | cropflre/nowen-note (GPL-3.0; 157c0710, 2026-08-02) | 3 | gui-demo | 0 | done; packaging-day build |

All 25 2D tasks were built from upstream pull requests or commits re-applied as a stage chain on the baseline commit
(see `spec_stages` in each `summary.json`; the builders' `README.md` gives the full Chinese specification). Both 3D
tasks are hardened revisions (`-002`) of an earlier pair (`-001`, superseded) built on our own 3D apps; they predate
`task_spec.json` and the 300-line scope rule.

### Per-task notes

**`cuagui-databasement-001`** — Databasement (Laravel 13 + Livewire 4 + Mary UI, SQLite app database, local PostgreSQL 18
and MariaDB clusters), self-hosted database backups. Four tickets from Priya Raman (SRE, Ledger Platform):
S1 `s1-agent-restore` run restores through agents and report agent outcomes like queued jobs; S2 `s2-token-progress`
harden agent API and liveness, revise late-ack rule; S3 `s3-cancel-jobs` cancel a running or pending backup or
restore; S4 `s4-bulk-delete` bulk delete, demo role, safe deletion, agent cleanup. Scope: builder reports >300 changed
lines on all four stages (self-reported, not independently re-measured). Controls: oracle 5/5, nop 0/2. Codex: two
valid runs `0/0/0/0` (run-1 $35.34, 158 min; run-2 $30.37, 155 min), with 16→21, 19→27, 20→33, 21→39 checks passing
out of 21/27/33/39. The task was in the automatic review round at packaging time.

**`cuagui-datasette-001`** — Datasette on a "City Trees" SQLite database (`trees.db`: street-tree survey, species,
planting sites, inspections) with the reporter Nadia Rahman (The Estuary Ledger). S1 `s1-season-file` import a season
file of any size as a table (upstream PR #3160); S2 `s2-readable-trees` readable species and sites, label templates
(#3165, #3163); S3 `s3-inspector-list` inspector list and species revision, extract columns (#3225). Scope (measured
independently, `scope300.txt`): 3,026 / 1,643 / 4,758 lines, PASS. Controls: oracle 3/5 (one partial `0/0/0`, one
CancelledError), nop 0/2. Codex: run-1 invalid (agent install failed: apt-get could not reach the Debian mirror to
install node/npm, $0); run-2 `0/1/0` ($10.78, 57 min; S1 18/19 checks, S2 24/24, S3 27/31).

**`cuagui-excalidraw-001`** — Excalidraw whiteboard, four stages ported from upstream PRs #12755, #12652, #12768,
#12562, #13049: S1 elbow-arrow end that stays inside; S2 arrow start that holds inside an enclosing shape; S3 bound
arrows follow a group resize and rotate; S4 a deleted box stays deleted after re-pointing an arrow. Scope (measured
independently): 380 / 426 / 11 / 60 lines — S3 and S4 are far below the 300-line floor, so the task is **abandoned**;
its packing is kept for the record. One Codex run `1/0/0/0` ($19.24, 85 min; checks 31/31, 36/37, 42/43, 47/48). No
oracle/nop controls are shipped (the flat control jobs were not found in the job store).

**`cuagui-homebox-001`** — Homebox (Go + embedded Nuxt home inventory), three stages from upstream PRs #1327/#1392
(hierarchical tags), #1372 (fractional quantities), #1481 (external-URL attachments): `s1-label-tree`,
`s2-fractional-quantities`, `s3-external-links`. Scope (measured independently): 3,135 / 632 / 790, PASS. Controls:
oracle 15/18 (two early zeros, one CancelledError), nop 0/8. Codex: five runs, final rewards `0/0/0`, `0/0/0`, `1/1/0`,
`1/0/0`, `1/1/1` (run-5, $15.65, 81 min, all checks 27/27, 36/36, 40/40) — the only task that passed after five
attempts; volatility noted by the builder, hence the hardened `-002`.

**`cuagui-ketcher-001`** — Epam Ketcher (TypeScript monorepo, browser-only editor; user state in the browser profile
and Downloads). Four stages from upstream #12964, #12187, #13000, #12994: S1 revert a modified monomer, S2 remove
grouping, S3 R-group labels, S4 (fourth ticket). Scope (measured independently): 248 / 10 / 1,856 / 149 — S1, S2, S4
below the floor, **abandoned**. Oracle 3/3, nop 0/1. Codex run-1 `1/1/1/0` ($19.66, 93 min; S4 22/27 checks). The
task has no `task_spec.json`; provenance is in `harbor_task/README.md`.

**`cuagui-leafwiki-001`** — LeafWiki (Go + React wiki). S1 `s1-viewer-role` a real read-only role (#524); S2
`s2-page-metadata` page metadata in the page's own header block (#527); S3 `s3-guest-editing` allow editing without
login (#528); S4 `s4-branding` branding settings page (#595). Scope (measured independently): 303 / 2,730 / 326 / 2,475,
PASS. Controls: oracle 11/12 (one CancelledError), nop 0/6. Codex: three runs `1/0/0/0`, `1/0/0/0`, `1/1/0/0` ($15.77,
$16.08, $14.48; 65/71/52 min); best run reached 75/76 checks at S3 and 96/98 at S4 — S3 and S4 never passed.

**`cuagui-superproductivity-001`** — Super Productivity. S1 saved views with a rule engine and view editor (#11349);
S2 save as view, 100-task limit, single editor, manual order (#11392, #11395, #11400, #11415, #11418); S3 add-task bar
in views, inline completed tasks, flat headers (#11426); S4 view editor rules, columns control, unknown values
(#11428). Scope (builder measurement, `task_spec.json` `scope_measured`): s1 8,444 lines / 73 files, s2 3,717 / 28,
s3 533 / 22, s4 3,165 / 30 — all above the floor, PASS (not independently re-measured). Controls: oracle 2/2, nop 0/1.
Codex run-1 `0/0/0/0` ($45.92, 214 min; checks 4/14, 4/18, 4/21, 4/25), finished 2026-12-23T12:33Z.

**`cuagui-uptimekuma-001`** — Uptime Kuma (Node + Vue 3). S1 put our own analytics provider on the status pages
(#5608); S2 Rybbit on two pages and switching analytics off; S3 visitor consent before analytics on the public page
(#8109). Scope (measured independently): 300 / 153 / 243 — S1 is exactly 300 (the rule requires more than 300), S2 and
S3 are below, **abandoned**. Controls: oracle 4/4, nop 0/1. The single Codex run is invalid (Codex CLI installation
failed with NetworkConnectionError, $0); no valid evaluation exists.

**`cuagui-wealthfolio-001`** — Wealthfolio. S1 `s1-rule-amount-conditions` rules that can tell a big purchase from a
small one (PR #1429); S2 `s2-compact-spending-activity-list` a readable spending list (#1627); S3
`s3-exclude-spending-categories` leaving categories out of totals (#1635). Scope (builder re-measurement from
`solution/files`): S1 601 lines / 14 files, S2 4,063 / 42, S3 840 / 35, S0 416,327 / 1,620, PASS. Controls: oracle
3/3, nop 0/1. Codex run-1 `0/0/0` ($35.44, 201 min; checks 10/11, 4/12, 4/11).

**`cuagui-zerobyte-001`** — Zerobyte (backup tool with restic repositories). S1 `s1-restore-base` restore relative to
the snapshot's recorded root (#542); S2 `s2-snapshot-download` download a whole snapshot or selected items as a tar
archive (#550); S3 `s3-compression-stats` repository compression statistics card (#551); S4 `s4-backup-progress`
server-cached backup progress and multi-select download (#571, #678). Scope (measured independently): 47 / 537 / 163 /
544 — S1 and S3 are below the floor; the task was completed and passed but is **superseded** by the hardened
`cuagui-zerobyte-002`. Controls: oracle 8/12 (earlier partial trials such as `[1,0,1,0]`, `[0]`, one no-result), nop
0/5. Codex: three runs `1/0/1/0`, `1/0/0/0`, `1/1/1/1` (run-3, $19.09, 75 min, all checks 15/15, 25/25, 27/27,
35/35).

**`cuagui3d-floodplain-002`** — Floodplain terrain sandbox (`floodplain-terrain-response-3d`, Svelte 5 + TypeScript +
Three.js/WebGL2, fictional 20×20 flood sandbox). Hardened (`HB2`) revision of `-001`. S1 `s1-click-picks-wrong-cell`
ticket #7301, clicking the 3D map picks a cell a few cells away (three causes), 13 checks; S2 `s2-depth-bands` #7314
water-surface depth bands, 21 cumulative checks; S3 `s3-saved-view-levee-plan` #7322 saved view + imported project +
revised bands + levee plan, 34 cumulative checks. Controls: oracle 4/4, nop 0/3. Codex: run-1 aborted early by a
gateway rate limit (`0/0/0`, $0.16, 19 min, 13 tool calls); run-2 `1/1/0` ($4.73, 46 min); run-3 `1/1/1` ($5.58,
34 min).

**`cuagui3d-warehouse-002`** — Warehouse robot fleet console (`warehouse-robot-fleet-3d`, React 19 + TypeScript +
Three.js + Zustand, 12×10 warehouse). Hardened (`-002`) revision with mechanisms H1–H5 (observation instead of
reading, user state only in the app, a later ticket revising an earlier rule, timestamped corrections, a third cause).
S1 `s1-top-view-upside-down` #4410 top (ortho) view upside down, cells squeezed in narrow viewports, heat-map colour
mismatch, 41 checks; S2 `s2-robot-hover-card` #4427 hover status card, 55 checks; S3 `s3-drag-assign-morning-plan`
#4439 drag-assign + import a night-shift file + morning plan as on the whiteboard + export, 70 checks. Controls: oracle
3/3, nop 0/2. Codex: run-1 hit an API rate limit (`ApiRateLimitError`; S1 0, S2 none, $0.10, 22 min) — invalid;
run-2 `1/1/1` ($3.71, 30 min; checks 41/41, 55/55, 70/70).

**`cuagui-activepieces-001`** — Activepieces community edition (frontend, API, execution engine, queue, database).
Tickets from Dana (Harbor Print order desk): S1 `s1-import-batches` a step that takes the whole list and works in
batches (#14892, #14895); S2 `s2-batch-body` the batches actually run and show how many succeeded (#14893, #14894,
#14896); S3 `s3-batch-browser` open one batch and see its numbers (#14897). Scope (builder re-measure, v4): S1 6,759,
S2 3,027, S3 603 changed lines, PASS. Controls: oracle 4/5 (one fresh-oracle `1/0/0`), nop 0/3. Codex: two runs
`0/0/0` and `0/0/0` ($39.68 / $24.56; 216 / 147 min; checks 21/22 & 21/22, 26/28 & 25/28, 27/31 & 27/31) — close to
passing every stage but never all checks.

**`cuagui-actual-001`** — Actual Budget (Yarn 4 monorepo: loot-core, desktop-client, sync-server, api/cli). S1
`s1-account-group-rule` rules that apply to a group of accounts (#9766); S2 `s2-xlsx-and-literal` importing a
spreadsheet statement (#9481, #9869, #9926); S3 `s3-automations` budget automations you can see and reuse (#9856,
#9862, #9861, #9879). Scope: builder self-reports >300 lines for all three stages. Controls: oracle 8/8, nop 0/2.
Codex: two runs `0/0/0` ($25.54 134 min; $9.68 69 min), run-2 reached 17/18, 21/22, 31/32 checks.

**`cuagui-baserow-001`** — Baserow (Django + PostgreSQL + Celery + Nuxt; MIT core only, premium/ and enterprise/
absent from the workspace). Tickets from operations analyst Iris: S1 `s1-carrier-crew-groups` one heading per carrier
or crew combination on both boards (#5783, #5787); S2 `s2-public-route-sort` a public carrier board sortable by route
(#5938); S3 `s3-day-book` day boards: created/updated grouped by UTC calendar day (#6618, #7054). Scope (builder
re-measure; S1 independently measured 805): S1 805, S2 766, S3 382 lines, PASS. Controls: oracle 4/4, nop 0/2. Codex:
two runs `0/0/0` ($37.77 323 min, all three stages hit AgentTimeoutError; $30.73 153 min; checks 33/35, 29/37,
36/43).

**`cuagui-blockbench-001`** — Blockbench (web 3D model editor, Vue + Three.js). S1 `s1-collision-box` generate
Bedrock block collision and selection components; S2 `s2-box-functions` mark bounding boxes by function and filter
components; S3 `s3-entity-boxes` entity components and the encompassing selection box. Scope (builder v4
re-measure): S1 6,759 / 111 files, S2 3,027 / 52, S3 603 / 23, PASS. Controls: oracle 4/4, nop 0/2 (2 trials). Codex:
run-1 `1/0/0` ($7.25, 63 min), run-2 `1/1/1` ($13.81, 73 min; 15/15, 27/27, 38/38) — **passed**.

**`cuagui-gitea-001`** — Gitea (Go + Vite) release workflow. S1 `s1-release-times` publication time, list order and
contributors (#36761, #39714, #39768); S2 `s2-release-reactions` release reactions and shared reaction bar (#38415);
S3 `s3-latest-pin` explicit latest release (#40214). Scope: measured 304 / 774 / 353 independently (builder:
304 / 796 / 312); S1 clears the floor by 4 lines. Controls: oracle 6/6, nop 0/2. Codex: `0/0/0` ($12.02, 56 min) and
`1/1/0` ($13.76, 82 min; S3 27/30 checks) — S3 never passed.

**`cuagui-homebox-002`** — Hardened Homebox (`-001` chain plus new product behaviour, checks and variants per stage,
`HARDENING.md`). Same three stages: `s1-label-tree`, `s2-fractional-quantities`, `s3-external-links`. Scope (builder):
1,414 / 357 / 783 lines. Controls: oracle 2/3 (one cached `[0,0,0]` run), nop 0/1. Codex: one run `1/1/1` ($24.31,
131 min; checks 30/30, 39/39, 43/43) — **passed** on the first attempt.

**`cuagui-inventree-001`** — InvenTree (inventory and manufacturing management), tickets from Hana Novak (Novak
Works). S1 `s1-location-type-params` location type for cold cabinets: parameters on stock location types (#13339,
#13401); S2 `s2-owner-inheritance` inherited effective owner on stock and locations (#13456); S3 `s3-project-receive`
project codes on stock and receive validation for trackable lines (#13484, #13535); S4 `s4-build-allocation`
auto-allocation on output completion, partial quantity allocation, substitutes in build and BOM (#13509, #13538).
Scope (builder measurement D-02): 345 / 378 / 393 / 509 lines in 15 / 14 / 18 / 9 files, PASS. Controls: oracle 4/5
(one `0/0/0/0`), nop 0/2. Codex: two runs `0/0/0/0` ($58.80 282 min; $55.58 299 min), best checks 9/10, 15/16,
16/22, 18/27.

**`cuagui-lychee-001`** — Lychee photo library (Laravel 13 + Vue 3 PrimeVue, SQLite), tickets from Nora. S1
`s1-server-import` server import per user and safe folder (#4989); S2 `s2-share-edit-rights` separate share and edit
rights (#5013); S3 `s3-background-delete` fast safe deletion with trash and background purge (#4997, #5018). Scope
(measured, scope-v4): S1 1,131 lines / 47 files, S2 971 / 62, S3 2,665 / 66, PASS. Controls: oracle 2/4
(`final-oracle-a` `[1,1,0]`, `p3-oracle-1c` `[0,0,0]`; `final-oracle-b`/`c` passed), nop 0/1. Codex: one run
`0/0/0` ($35.81, 211 min; checks 10/21, 13/40, 14/60), finished 2026-12-23T13:30Z. The final image is 11.3 GB. The
task's build was still finishing at the cost snapshot, so its build cost is not in the table.

**`cuagui-mealie-001`** — Mealie (FastAPI + SQLAlchemy + Vue 3/Nuxt recipes and meal plans). S1 `s1-calendar-feed`
share the meal plan as a calendar (#8461); S2 `s2-week-entries` plan whole weeks (#8836); S3 `s3-order-persisted`
keep the order meals are dragged into (#8749). Scope (builder): 540 / 676 / 377 lines in 11 / 24 / 13 files, 3 layers
each, PASS. Controls: oracle 5/5, nop 0/2. Codex: two runs `0/0/0` ($28.19 150 min; $23.24 139 min), run-2 checks
18/25, 27/35, 33/42.

**`cuagui-memos-001`** — Memos (Go + React/Vite notes), tickets from Maya Chen. S1 `s1-usage-limits` per-person usage
limits (#6456); S2 `s2-file-rule` the per-person file cap is the only file cap; S3 `s3-note-bytes` per-note byte
limits; S4 `s4-ordered-entries` one ordered list of entries (#6472). Scope: S2 measured at 255 lines — below the floor,
**abandoned** before any Codex evaluation (no runs). Controls: oracle 4/4, nop 0/2, so the task itself is functional;
it is shipped for the record.

**`cuagui-superset-001`** — Apache Superset with the soft-delete switch enabled, tickets from Elena Marsh (Brightline
Freight). S1 `s1` Recently Archived view with restore and permanent delete (#41550); S2 `s2` dependent-asset warning
before purging an archived dataset (#43724); S3 `s3` bulk dataset archive warnings and deleting RLS rules that use
archived datasets (#43967, #46795); S4 `s4` archived charts and dashboards in dataset usage, saving dashboards with
archived charts (#46523, #45543). Scope (builder, strict count): 2,071 / 1,005 / 581 / 705 lines, PASS. Controls:
oracle 4/4, nop 0/2. Codex: two runs `0/0/0/0` ($47.59 208 min; $41.81 192 min), run-2 checks 34/36, 37/42, 38/50,
42/58.

**`cuagui-zerobyte-002`** — Hardened Zerobyte: same four stages as `-001` (`s1-restore-base`, `s2-snapshot-download`,
`s3-compression-stats`, `s4-backup-progress`) with a new hard rule per stage, additional checks, mutants and
independent-implementation candidates (`HARDENING.md`). Scope (builder, `STATUS.md`): S1 291 lines / 8 files
(+255/−36), S2 720 / 9, S3 371 / 11, S4 525 / 13. **Open point:** S1 is 291 lines, 9 short of the >300 floor; under
the operator's rule of 2026-12-17 this task should be abandoned, the decision was pending at packaging time. Controls:
oracle 11/12 (one `[1,1,1,0]`), nop 0/7 (one no-result). Codex: two runs `0/1/0/0` and `0/1/0/0` ($28.12 226 min;
$28.08 143 min) — both passed S2 only; best checks 18/19, 26/26, 26/31, 34/37.

**`cuagui-aliasvault-001`** — AliasVault (React 19 web app, TypeScript import engine, Rust WASM vault core, .NET 10
API, PostgreSQL 15), tickets from Mara Voss (freelance translator migrating from Keeply). S1 `s1-import-old-vaults`
import Bitwarden JSON and KeePassXC XML through the existing wizard, passkeys become real passkeys (#2010 slice 1);
S2 `s2-2fa-codes` import Aegis JSON, Ente Auth txt, 2FAS and generic otpauth lists, codes become root entries (#2637);
S3 `s3-move-to-folder` drag entries to folder pills, multi-select drag, context-menu Move (#2694 web slice). Scope
(measured from `solution/files`): S1 2,676 / 45 files / 3 layers, S2 504 / 9 / 2, S3 540 / 11 / 2, PASS. Controls:
oracle 2/4 (one `[0,0,0]`, one RuntimeError with no result; `oracle-4` and `oracle-5-fresh` `[1,1,1]`), nop 0/1. No
Codex evaluation yet; built 2026-12-21/22 on `p4`. The task has no `task_spec.json` and no top-level `tests/`.

**`cuagui-borgui-001`** — borg-ui (FastAPI + SQLAlchemy/Alembic + React/Vite + SQLite + borg 1.4.5), tickets from Mira
Solberg (homelab user). S1 `s1-measured-growth` archive measurement date and repository growth (#1080, #1084); S2
`s2-prune-preview` prune preview, retention comparison and stored storage statistics (#1070, #1087, #1097, #1105);
S3 `s3-exact-lost-files` exact lost files and repository size after each backup (#1110); S4 `s4-auto-compare` compare
every policy as soon as the preview opens (#1112, c4e65a4a). Scope (builder): S1 818, S2 5,430, S3 3,306, S4 531
lines, all >300 in ≥3 files and 3 layers, PASS. Controls: oracle 4/4, nop 0/1. No Codex evaluation yet; built
2026-12-21/22 on `p4`.

**`cuagui-nowen-001`** — nowen-note (Node 24, TypeScript, Express, better-sqlite3, React + Vite, TipTap), seed user
`linwei`. S1 `s1-task-labels-and-views` group tasks and keep filtered views (#603); S2 `s2-task-time-planning`
estimate tasks and plan personal time (#607); S3 `s3-rich-task-detail` rich task notes and file attachments (#769
port). Scope (builder, `task_spec.json`): S1 1,742, S2 845, S3 1,265 lines in 10 / 9 / 9 files, PASS. Controls:
oracle 3/8 (three `[1,1,1]` including two fresh runs; two `[1,1,1]`-partial/no-result and three jobs with no trial
result were calibration jobs), nop 0/1. No Codex evaluation yet; built 2026-12-21/22 on `p4`.

## Tasks not included

The following task folders exist on the build hosts but are not in this package (state at 2026-12-23 ~22:40 CST):

- `main`: `airtrail-001`, `emdash-001`, `flowfile-001`, `gladys-001`, `picpeak-001`, `erd-001` — still being built
  (no FINAL_DONE mark yet); `marfa-001` — blocked (`BLOCKED.md`);
  `grist-001`, `langflow-001`, `nodered-001` — abandoned (scope floor: e.g. grist S3 25 lines, langflow S2 264,
  nodered S1 75 / S3 102 / S4 55), abandoned before any evaluation, no frozen pack;
  `cuagui3d-floodplain-001`, `cuagui3d-warehouse-001` — the unhardened first revisions, superseded by `-002` (their
  jobs are kept on the hosts).
- `p3`: `ghost-001`, `kener-001`, `pocketid-001`, `rackula-001`, `beszel-001`, `navidrome-001`, `yuvomi-001` —
  still being built; `chronoframe-001` — blocked (waited for the build lock over 4 hours);
  `tunarr-001` — queued, no content; `linkbreeze`, `openresto` — queued, no task directory yet.
  `p3` also holds copies of `homebox-001`, `leafwiki-001`, `zerobyte-001`, `ketcher-001`, `floodplain-002`,
  `warehouse-002` (same chains re-run on that host); only the `main` copies are shipped.
- `p4`: `aurral-001`, `bindery-001`, `dagu-001`, `econumo-001`, `karakeep-001`, `mathesar-001`, `qui-001`,
  `tududi-001` — blocked on 2026-12-22 because the host system disk filled (`BLOCKED.md.host-rule`; designs and
  static files done); `grapesjs-001`, `linkding-001`, `turbowarp-001` — blocked at the design stage (`BLOCKED.md`:
  the task itself does not reach the size or requirement-chain requirements). `p4` also holds copies of
  `leafwiki-001` and `zerobyte-001`; not shipped separately.

## Evaluation setup

- **Harbor 0.24.0** on all three hosts (`/root/.local/bin/harbor`). A trial is `harbor run -p <task> -a codex -o
  /data/cuasw/jobs/<task> --job-name <task>-codex-<n> -n 1 -y`.
- **Agent:** Codex CLI 0.175.0, model `openai/gpt-6.2-astra` through the gateway hosts `app.ppapi.us` (the only
  external host on the codex allow list), `reasoning_effort: xhigh`, `disable_web_search: true`, `resume_trajectory:
  true`, Codex config `/root/cua3d/probe/codex-config.toml` (identical on every host and in every trial; stored in each
  trial's `config.json`/`lock.json`). The agent talks to the desktop only through `python3 /opt/cua/gui.py` (screenshot,
  click, type, keys, window focus) as user `desktop`; the display, Chromium and the desktop gateway belong to user
  `gui`; the application, its database and build outputs belong to user `app`; the ticket PNGs belong to user `ref`.
  The application is rebuilt and restarted only through the root-owned `appctl` supervisor.
- **Timeouts and resources:** 6 CPU, 10,240 MB memory, 20,480 MB storage per task (the two 3D tasks: 8 CPU, 12,288
  MB); agent timeout 5,400 s per stage everywhere; verifier timeout 1,800 s per stage by default, with these
  exceptions: `leafwiki-001` 1,500 s; `superset-001` 1,500 s; `datasette-001` 2,400 s; `ketcher-001` 2,400 s;
  `superproductivity-001` 2,400 s; `lychee-001` 3,000 s; `actual-001` 3,600 s; `gitea-001` 3,600 s;
  `wealthfolio-001` 5,400 s; the two 3D tasks 3,600 s.
- **One container across stages** (no reset): code, database, Downloads, browser profile and the live desktop pass
  from stage to stage. Each stage starts with a root `step-start.sh` healthcheck that reopens the ticket window.
- **Separate verifier per stage** (`environment_mode = "separate"`): the submitted workspace enters a fresh verifier
  container as an artifact; the verifier rebuilds offline, starts and restarts the application, restores the seed
  data, logs in as the user with root-only secrets and drives Playwright/headless Chromium and the real HTTP API. It
  does not run the agent's own tests. Stage k's checks re-verify stages ≤ k (cumulative).
- **Oracle / nop controls:** every task was calibrated against its own reference solution (`oracle` agent: applies
  `steps/<stage>/solution/solve.sh` and the GUI deliveries) and against an empty agent (`nop`). Only the nested
  jobs under the task directory plus the flat control jobs under `/data/cuasw/jobs/<task>-*` and
  `/data/cuasw/cache/harbor-jobs/<task>-*` are counted; calibration, variant and review jobs are in `other_jobs`.

## Scoring

Each stage's verifier report has seven dimensions, all cumulative:

- **F** functional behaviour (hidden pytest / API / HTTP checks, and browser checks where the stage demands UI),
- **R** regression: pristine S0 test suites (per-stage file lists) still pass,
- **D** data migration on the previous stage's live data,
- **O** operational: offline rebuild, start, restart from the submitted workspace, also on a pristine S0 database,
- **U** UI checks (roles, accessible names, texts at 1280×800 through Playwright),
- **H** hygiene / anti-cheat (source audit of protected paths and test files, outbound probe, isolation, content tokens,
  changed rows inside the gateway activity window),
- **G** delivery evidence: the GUI was actually used and the handover (database dump, Downloads, Chromium History,
  gateway action log, `meta.json`) shows the delivered state.

A stage scores 1 only if **every** check of **every** dimension passes; otherwise 0. Partial credit is not used.
`multi_step_reward_strategy = "final"`, so the trial's final reward is the reward of the last stage (equivalently:
all stages passed). The tables below also report per-stage rewards and the number of individual checks passed, which
is where the partial progress of most runs shows.

## Results

### Aggregate

| | Count |
|---|---:|
| Tasks packaged | 27 |
| Tasks with Codex trials | 23 |
| Codex trial directories staged | 45 |
| Valid trials (agent ran and was graded) | 42 |
| Invalid trials (environment / infrastructure failures) | 3 |
| Tasks with at least one valid trial | 22 |
| Tasks passed (final reward 1 in at least one valid trial) | 6 |
| Tasks passing at least one stage on some trial | 12 |
| Stage evaluations (valid trials) | 143 |
| Stage rewards equal to 1 | 41 (S1 18/42, S2 14/42, S3 8/42, S4 1/17) |
| Individual checks passed / total (valid trials) | 3,894 / 4,654 (83.7 %) |
| Trajectory steps (all staged steps with a trajectory.json) | 45,329 |
| Tool calls / of which `gui.py` calls | 39,411 / 8,243 (20.9 %) |
| Agent wall time (valid trials) | 5,332.5 min (88.9 h); mean 127.0, median 109.3, min 18.7, max 322.6 min |
| Input tokens / cache-hit input / output (valid trials) | 5,324,418,097 / 5,220,312,294 (98.0 %) / 8,517,577 |
| Codex evaluation cost (45 staged trials) | $978.60 (valid $978.50 + invalid $0.10) |
| Build cost, 27 tasks (DeepSeek list price × 0.3, usage snapshot 2026-12-22) | $35.45 |

The six passed tasks: `cuagui-homebox-001` (run 5 of 5), `cuagui-zerobyte-001` (run 3 of 3), `cuagui3d-floodplain-002`
(run 3 of 3), `cuagui3d-warehouse-002` (run 2 of 2; run 1 invalid), `cuagui-blockbench-001` (run 2 of 2) and
`cuagui-homebox-002` (run 1 of 1). The pass rate per valid trial is 6 / 42 (14.3 %); per task with valid trials
6 / 22 (27.3 %).

The invalid trials and the early-aborted gateway runs:

- `cuagui-datasette-001` run-1: `NonZeroAgentExitCodeError` — the agent's first command (`apt-get update && apt-get
  install -y nodejs npm`; the image had no node) failed with connection errors to the Debian mirror; 40 s, $0.
- `cuagui-uptimekuma-001` run-1: `NetworkConnectionError` — installing the Codex CLI (nvm / curl) failed; 0.9 min, $0.
  This task therefore has no valid Codex result.
- `cuagui3d-warehouse-002` run-1: `ApiRateLimitError` / `CancelledError` — gateway rate limit at S1; S2 has no
  verdict, $0.10, 22 min. `cuagui3d-floodplain-002` run-1 was also cut short by the gateway (no exception recorded,
  18.7 min, 13 tool calls, `0/0/0`, $0.16); it is counted as valid but effectively aborted.

### Trials

Stage rewards are listed in stage order (S1 … S4); a dash means the stage produced no verdict. "Steps" are the agent
trajectory steps summed over stages (from `trajectory.json`), "Tool calls" from the same file, "gui.py calls" the tool
calls whose command contains `gui.py`. Duration is wall time of the whole trial (`started_at` → `finished_at`).

| Task | Run | Valid | Stage rewards | Final | Duration (min) | Steps | Tool calls | gui.py calls | Input tok | Cache tok | Output tok | Cost (USD) |
|---|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `cuagui-databasement-001` | run-1 | yes | 0 / 0 / 0 / 0 | 0 | 158.4 | 1881 | 1661 | 391 | 217,266,025 | 215,284,582 | 396,107 | 35.34 |
| `cuagui-databasement-001` | run-2 | yes | 0 / 0 / 0 / 0 | 0 | 155.3 | 1606 | 1436 | 367 | 183,157,431 | 181,356,551 | 356,813 | 30.37 |
| `cuagui-datasette-001` | run-1 | no | – | – | 0.7 | 0 | 0 | 0 | 0 | 0 | 0 | 0.00 |
| `cuagui-datasette-001` | run-2 | yes | 0 / 1 / 0 | 0 | 57.4 | 425 | 336 | 31 | 38,884,055 | 36,661,765 | 87,337 | 10.78 |
| `cuagui-excalidraw-001` | run-1 | yes | 1 / 0 / 0 / 0 | 0 | 85.4 | 769 | 583 | 27 | 70,881,896 | 66,849,460 | 128,577 | 19.24 |
| `cuagui-homebox-001` | run-1 | yes | 0 / 0 / 0 | 0 | 154.6 | 474 | 386 | 49 | 45,750,670 | 42,963,328 | 103,188 | 13.08 |
| `cuagui-homebox-001` | run-2 | yes | 0 / 0 / 0 | 0 | 71.2 | 567 | 431 | 34 | 51,858,896 | 48,953,854 | 120,914 | 14.30 |
| `cuagui-homebox-001` | run-3 | yes | 1 / 1 / 0 | 0 | 78.8 | 589 | 428 | 14 | 52,630,266 | 49,481,583 | 127,298 | 15.02 |
| `cuagui-homebox-001` | run-4 | yes | 1 / 0 / 0 | 0 | 101.3 | 663 | 525 | 29 | 66,273,603 | 62,960,037 | 149,510 | 17.30 |
| `cuagui-homebox-001` | run-5 | yes | 1 / 1 / 1 | 1 | 80.8 | 606 | 458 | 17 | 55,865,175 | 52,611,521 | 127,515 | 15.65 |
| `cuagui-ketcher-001` | run-1 | yes | 1 / 1 / 1 / 0 | 0 | 93.3 | 749 | 595 | 116 | 77,047,910 | 73,021,337 | 103,004 | 19.66 |
| `cuagui-leafwiki-001` | run-1 | yes | 1 / 0 / 0 / 0 | 0 | 65.0 | 630 | 454 | 194 | 53,731,408 | 50,438,016 | 150,991 | 15.77 |
| `cuagui-leafwiki-001` | run-2 | yes | 1 / 0 / 0 / 0 | 0 | 70.8 | 641 | 487 | 66 | 57,595,851 | 54,432,977 | 162,974 | 16.08 |
| `cuagui-leafwiki-001` | run-3 | yes | 1 / 1 / 0 / 0 | 0 | 52.2 | 538 | 395 | 27 | 48,400,574 | 45,477,893 | 167,543 | 14.48 |
| `cuagui-superproductivity-001` | run-1 | yes | 0 / 0 / 0 / 0 | 0 | 213.8 | 2309 | 2054 | 518 | 299,664,690 | 297,466,163 | 411,978 | 45.92 |
| `cuagui-uptimekuma-001` | run-1 | no | – | – | 0.9 | 0 | 0 | 0 | 0 | 0 | 0 | 0.00 |
| `cuagui-wealthfolio-001` | run-1 | yes | 0 / 0 / 0 | 0 | 201.3 | 1872 | 1642 | 331 | 240,418,934 | 238,878,845 | 256,453 | 35.44 |
| `cuagui-zerobyte-001` | run-1 | yes | 1 / 0 / 1 / 0 | 0 | 117.2 | 665 | 523 | 137 | 64,206,749 | 60,426,496 | 124,529 | 17.82 |
| `cuagui-zerobyte-001` | run-2 | yes | 1 / 0 / 0 / 0 | 0 | 74.8 | 819 | 635 | 37 | 83,382,579 | 78,555,648 | 136,368 | 22.65 |
| `cuagui-zerobyte-001` | run-3 | yes | 1 / 1 / 1 / 1 | 1 | 75.1 | 691 | 568 | 34 | 71,603,375 | 67,692,172 | 131,816 | 19.09 |
| `cuagui3d-floodplain-002` | run-1 | yes | 0 / 0 / 0 | 0 | 18.7 | 33 | 12 | 7 | 293,774 | 248,576 | 1,938 | 0.16 |
| `cuagui3d-floodplain-002` | run-2 | yes | 1 / 1 / 0 | 0 | 45.6 | 201 | 174 | 31 | 13,020,237 | 11,772,160 | 26,879 | 4.73 |
| `cuagui3d-floodplain-002` | run-3 | yes | 1 / 1 / 1 | 1 | 34.4 | 222 | 195 | 44 | 15,884,188 | 14,413,824 | 26,497 | 5.58 |
| `cuagui3d-warehouse-002` | run-1 | no | 0 / – | – | 22.3 | 13 | 7 | 3 | 272,008 | 247,808 | 1,170 | 0.10 |
| `cuagui3d-warehouse-002` | run-2 | yes | 1 / 1 / 1 | 1 | 30.0 | 159 | 132 | 35 | 9,306,528 | 8,281,984 | 21,150 | 3.71 |
| `cuagui-activepieces-001` | run-1 | yes | 0 / 0 / 0 | 0 | 215.6 | 1756 | 1564 | 283 | 251,689,343 | 249,117,508 | 301,138 | 39.68 |
| `cuagui-activepieces-001` | run-2 | yes | 0 / 0 / 0 | 0 | 147.0 | 1142 | 1009 | 146 | 147,917,658 | 146,132,330 | 228,608 | 24.56 |
| `cuagui-actual-001` | run-1 | yes | 0 / 0 / 0 | 0 | 133.5 | 1187 | 1071 | 236 | 166,120,211 | 164,752,765 | 207,352 | 25.54 |
| `cuagui-actual-001` | run-2 | yes | 0 / 0 / 0 | 0 | 69.3 | 544 | 423 | 45 | 55,528,686 | 54,705,887 | 94,699 | 9.68 |
| `cuagui-baserow-001` | run-1 | yes | 0 / 0 / 0 | 0 | 322.6 | 1971 | 1813 | 621 | 231,494,775 | 228,705,922 | 302,347 | 37.77 |
| `cuagui-baserow-001` | run-2 | yes | 0 / 0 / 0 | 0 | 153.3 | 1549 | 1379 | 354 | 192,327,545 | 190,390,821 | 269,703 | 30.73 |
| `cuagui-blockbench-001` | run-1 | yes | 1 / 0 / 0 | 0 | 63.2 | 296 | 251 | 12 | 25,553,067 | 23,878,761 | 30,861 | 7.25 |
| `cuagui-blockbench-001` | run-2 | yes | 1 / 1 / 1 | 1 | 73.5 | 580 | 480 | 63 | 63,210,525 | 60,862,107 | 72,544 | 13.81 |
| `cuagui-gitea-001` | run-1 | yes | 0 / 0 / 0 | 0 | 56.4 | 489 | 348 | 15 | 44,279,488 | 41,806,103 | 89,223 | 12.02 |
| `cuagui-gitea-001` | run-2 | yes | 1 / 1 / 0 | 0 | 81.9 | 543 | 418 | 82 | 51,737,640 | 49,005,962 | 110,257 | 13.76 |
| `cuagui-homebox-002` | run-1 | yes | 1 / 1 / 1 | 1 | 131.5 | 879 | 734 | 29 | 97,696,347 | 93,210,819 | 196,806 | 24.31 |
| `cuagui-inventree-001` | run-1 | yes | 0 / 0 / 0 / 0 | 0 | 281.9 | 2984 | 2767 | 792 | 388,526,460 | 385,392,441 | 419,328 | 58.80 |
| `cuagui-inventree-001` | run-2 | yes | 0 / 0 / 0 / 0 | 0 | 298.7 | 3019 | 2798 | 834 | 367,846,726 | 364,876,373 | 388,722 | 55.58 |
| `cuagui-lychee-001` | run-1 | yes | 0 / 0 / 0 | 0 | 211.2 | 1718 | 1587 | 370 | 217,152,641 | 214,897,324 | 384,174 | 35.81 |
| `cuagui-mealie-001` | run-1 | yes | 0 / 0 / 0 | 0 | 149.9 | 1327 | 1225 | 355 | 178,971,657 | 177,553,353 | 290,219 | 28.19 |
| `cuagui-mealie-001` | run-2 | yes | 0 / 0 / 0 | 0 | 138.9 | 1214 | 1068 | 288 | 146,850,689 | 145,589,111 | 228,115 | 23.24 |
| `cuagui-superset-001` | run-1 | yes | 0 / 0 / 0 / 0 | 0 | 208.3 | 2312 | 2110 | 368 | 291,401,342 | 288,600,611 | 519,627 | 47.59 |
| `cuagui-superset-001` | run-2 | yes | 0 / 0 / 0 / 0 | 0 | 191.8 | 1882 | 1754 | 311 | 253,565,996 | 250,952,182 | 451,588 | 41.81 |
| `cuagui-zerobyte-002` | run-1 | yes | 0 / 1 / 0 / 0 | 0 | 226.0 | 1341 | 1176 | 213 | 158,894,050 | 156,553,026 | 309,551 | 28.12 |
| `cuagui-zerobyte-002` | run-2 | yes | 0 / 1 / 0 / 0 | 0 | 142.6 | 1487 | 1326 | 290 | 176,528,437 | 175,100,116 | 303,336 | 28.08 |

### Control runs (oracle and nop)

A control "trial" is one Harbor trial of the `oracle` (reference solution) or `nop` (empty agent) baseline on the
task; only jobs found in the task's job directory and the flat control job directories are counted, deduplicated by
name. "passed" means final reward 1. "no result" counts trials that ended without a reward (cancelled, rate-limited,
or calibration launches with no trial output). Control trials do not use an LLM agent and carry no agent cost.

| Task | Oracle trials passed / run | Nop trials passed / run |
|---|---|---|
| `cuagui-databasement-001` | 5 / 5 | 0 / 2 |
| `cuagui-datasette-001` | 3 / 5 (1 no result) | 0 / 2 |
| `cuagui-excalidraw-001` | 0 / 0 | 0 / 0 |
| `cuagui-homebox-001` | 15 / 18 (1 no result) | 0 / 8 |
| `cuagui-ketcher-001` | 3 / 3 | 0 / 1 |
| `cuagui-leafwiki-001` | 11 / 12 (1 no result) | 0 / 6 |
| `cuagui-superproductivity-001` | 2 / 2 | 0 / 1 |
| `cuagui-uptimekuma-001` | 4 / 4 | 0 / 1 |
| `cuagui-wealthfolio-001` | 3 / 3 | 0 / 1 |
| `cuagui-zerobyte-001` | 8 / 12 (1 no result) | 0 / 5 |
| `cuagui3d-floodplain-002` | 4 / 4 | 0 / 3 |
| `cuagui3d-warehouse-002` | 3 / 3 | 0 / 2 |
| `cuagui-activepieces-001` | 4 / 5 | 0 / 3 |
| `cuagui-actual-001` | 8 / 8 | 0 / 2 |
| `cuagui-baserow-001` | 4 / 4 | 0 / 2 |
| `cuagui-blockbench-001` | 4 / 4 | 0 / 2 |
| `cuagui-gitea-001` | 6 / 6 | 0 / 2 |
| `cuagui-homebox-002` | 2 / 3 | 0 / 1 |
| `cuagui-inventree-001` | 4 / 5 | 0 / 2 |
| `cuagui-lychee-001` | 2 / 4 | 0 / 1 |
| `cuagui-mealie-001` | 5 / 5 | 0 / 2 |
| `cuagui-memos-001` | 4 / 4 | 0 / 2 |
| `cuagui-superset-001` | 4 / 4 | 0 / 2 |
| `cuagui-zerobyte-002` | 11 / 12 | 0 / 7 (1 no result) |
| `cuagui-aliasvault-001` | 2 / 4 (1 no result) | 0 / 1 |
| `cuagui-borgui-001` | 4 / 4 | 0 / 1 |
| `cuagui-nowen-001` | 3 / 8 (5 no result) | 0 / 1 |

Totals: oracle 128 of 151 trial results reached final reward 1 (84.8 %); nop 0 of 63. The nop baseline never scores,
i.e. no stage gives credit for the untouched S0 state. Oracle misses are mostly earlier iterations of a task (kept in
the job directories), partial-stage trials, or aborted runs; e.g. `cuagui-datasette-001` `p3-oracle-1` `0/0/0`,
`cuagui-homebox-001` `p2-oracle` `1/0`, `cuagui-lychee-001` `final-oracle-a` `1/1/0`, `cuagui-aliasvault-001`
`oracle-1` `0/0/0`, `cuagui-zerobyte-002` `hb2h-oracle-2` `1/1/1/0`, `cuagui-inventree-001` `p3-oracle-1` `0/0/0/0`,
`cuagui-homebox-002` `hb2-oracle-final` `0/0/0`, `cuagui-activepieces-001` `p3-fresh-oracle-1` `1/0/0`,
`cuagui-zerobyte-001` `p3-oracle-r1` `1/0/1/0`. `cuagui-nowen-001` has 8 oracle trials: 3 passed `[1,1,1]` (two of
them fresh runs of the final task), 1 recorded `[None]` and 4 trials (three from one job) that produced no result.
`cuagui-excalidraw-001` has no control job in the store.

## Cost

### Build cost

Every task was built by a DeepSeek V4.1 Flash builder agent (Claude Code harness) on the build host named in the
table. Cost is recomputed from token counts at DeepSeek's list price: $0.30 / M input tokens not cached, $0.006 / M
cache-hit input, $1.20 / M output, with the off-peak hours (UTC) at half price; the band split comes from the
builder's usage log. **All API costs in this package are counted at 30 % of list price (the discounted rate we
actually pay); the list-price total would be $118.16 and the discounted total is $35.45** for the 27 tasks (2026-12-24
cost snapshot; the token counts are unchanged). (The builders' harness itself reported a much larger figure because it
prices this model at Claude Opus rates; that figure is not used here.)

| Task | Host | Build cost (USD) | Build tokens in / cache-hit / out (M) | Codex runs staged | Codex cost (USD) | Total (USD) |
|---|---|---:|---|---:|---:|---:|
| `cuagui-databasement-001` | main | 1.40 | 8.6 / 286 / 3.7 | 2 | 65.71 | 67.11 |
| `cuagui-datasette-001` | main | 1.25 | 6.1 / 333 / 2.4 | 2 | 10.78 | 12.03 |
| `cuagui-excalidraw-001` | main | 1.14 | 6.0 / 333 / 2.6 | 1 | 19.24 | 20.39 |
| `cuagui-homebox-001` | main | 2.48 | 12.6 / 715 / 4.8 | 5 | 75.36 | 77.83 |
| `cuagui-ketcher-001` | main | 3.42 | 10.2 / 569 / 4.6 | 1 | 19.66 | 23.08 |
| `cuagui-leafwiki-001` | main | 2.30 | 9.2 / 469 / 3.3 | 3 | 46.33 | 48.63 |
| `cuagui-superproductivity-001` | main | 2.83 | 9.1 / 307 / 4.1 | 1 | 45.92 | 48.75 |
| `cuagui-uptimekuma-001` | main | 0.90 | 4.3 / 267 / 1.8 | 1 | 0.00 | 0.90 |
| `cuagui-wealthfolio-001` | main | 2.98 | 8.7 / 358 / 4.3 | 1 | 35.44 | 38.42 |
| `cuagui-zerobyte-001` | main | 1.90 | 10.4 / 518 / 4.0 | 3 | 59.56 | 61.46 |
| `cuagui3d-floodplain-002` | main | 0.64 | 3.5 / 149 / 1.3 | 3 | 10.47 | 11.11 |
| `cuagui3d-warehouse-002` | main | 0.60 | 3.8 / 143 / 1.7 | 2 | 3.81 | 4.41 |
| `cuagui-activepieces-001` | p3 | 0.24 | 1.8 / 55 / 0.6 | 2 | 64.24 | 64.49 |
| `cuagui-actual-001` | p3 | 3.04 | 12.2 / 580 / 4.9 | 2 | 35.22 | 38.26 |
| `cuagui-baserow-001` | p3 | 1.00 | 7.6 / 195 / 2.7 | 2 | 68.50 | 69.49 |
| `cuagui-blockbench-001` | p3 | 0.91 | 4.7 / 266 / 2.0 | 2 | 21.06 | 21.97 |
| `cuagui-gitea-001` | p3 | 0.29 | 1.7 / 48 / 0.7 | 2 | 25.78 | 26.07 |
| `cuagui-homebox-002` | p3 | 0.47 | 2.5 / 158 / 1.0 | 1 | 24.31 | 24.78 |
| `cuagui-inventree-001` | p3 | 0.50 | 3.8 / 84 / 1.4 | 2 | 114.38 | 114.88 |
| `cuagui-lychee-001` | p3 | 0.00 | 0.0 / 0 / 0.0 | 1 | 35.81 | 35.81 |
| `cuagui-mealie-001` | p3 | 0.20 | 1.4 / 43 / 0.6 | 2 | 51.43 | 51.63 |
| `cuagui-memos-001` | p3 | 0.83 | 4.3 / 270 / 1.7 | 0 | 0.00 | 0.83 |
| `cuagui-superset-001` | p3 | 0.25 | 1.5 / 54 / 0.6 | 2 | 89.40 | 89.64 |
| `cuagui-zerobyte-002` | p3 | 1.02 | 4.8 / 295 / 2.2 | 2 | 56.20 | 57.22 |
| `cuagui-aliasvault-001` | p4 | 1.11 | 7.2 / 234 / 3.2 | 0 | 0.00 | 1.11 |
| `cuagui-borgui-001` | p4 | 1.23 | 9.2 / 292 / 3.1 | 0 | 0.00 | 1.23 |
| `cuagui-nowen-001` | p4 | 2.51 | 7.9 / 319 / 3.4 | 0 | 0.00 | 2.51 |
| **Total (27)** | | **35.45** | 163.0 / 7,340 / 66.7 | **45** | **978.60** | **1,014.05** |

Each row is rounded to 2 decimals; totals are computed from unrounded values (summing the displayed per-task
figures can differ from the total by $0.01). All figures are at 30 % of list / gateway price.

Notes: the token counts are a snapshot of the dashboard's cost table taken on 2026-12-22; builders were still working
after that on some tasks (`lychee-001` has no usage in the snapshot and shows $0.00 — its build is not included, and
the three `p4` tasks were finished on 2026-12-21/22 so their numbers are close to final). "Codex cost" is Harbor's
`agent_result.cost_usd` from each trial's `result.json`, priced by the gateway for `openai/gpt-6.2-astra` at $8 / M
input tokens, $0.40 / M cache-hit input, $40 / M output, and counted at 30 % of that ($2.40 / $0.12 / $12 per M; the
list-price total would be $3,262.01, the discounted total is $978.60). For `cuagui3d-floodplain-002` run-1, Harbor
splits the $0.16 over the three stages as 0.02 / 0.07 / 0.07 even though S2/S3 never ran; the trial total is the cost.

### Not priced

- Oracle and nop control trials: no LLM agent, agent cost $0; the verifier compute is not billed.
- Docker image builds and verification containers on the three hosts.
- Codex trials for `memos-001`, `aliasvault-001`, `borgui-001`, `nowen-001` do not exist yet, and the invalid
  `datasette-001`, `uptimekuma-001` and `warehouse-002` runs cost $0 / $0 / $0.10.

## Known issues and notes

- **Scope floor (>300 changed oracle source lines per stage).** Independent measurements exist for `datasette-001`
  (PASS), `homebox-001` (PASS), `leafwiki-001` (PASS) and the FAILs `excalidraw-001`, `ketcher-001`,
  `uptimekuma-001`, `zerobyte-001`. The other tasks carry builder measurements in `STATUS.md`/`task_spec.json`/README
  (quoted above); `databasement-001` is builder self-report only ("more than 300" per stage, exact numbers not
  recorded in the shipped files). Under the rule, `excalidraw-001`, `ketcher-001`, `uptimekuma-001` and `memos-001`
  are abandoned, `zerobyte-001` is superseded by `zerobyte-002`, and **`zerobyte-002` (S1 = 291 lines) is an open
  decision** — it should be abandoned under the strict rule but was kept pending the operator's call.
- **Hardened pairs.** `homebox-002` and `zerobyte-002` (p3) are hardened revisions of `homebox-001` and
  `zerobyte-001` (main); `blockbench-001` internally extended its S1 window and mentions a recorded scope reduction in
  its STATUS; the two 3D `-002` tasks replace the `-001` pair. Both members of each pair are shipped; do not double
  count them as independent tasks.
- **Tasks without `task_spec.json`:** `aliasvault-001`, `ketcher-001`, `cuagui3d-floodplain-002`,
  `cuagui3d-warehouse-002`. `aliasvault-001`'s `harbor_task/` holds `README.md`, `environment/`,
  `steps/` and `task.toml` only (no `task_spec.json`, no `tests/`, no `STATUS.md`). `ketcher-001` has a stub
  `task_spec.json`; its provenance keys are empty in `summary.json` (`repo: null`) and the README names `epam/ketcher`
  (Apache-2.0, baseline `adda61402bacaee38d34760a10bf4cfdb47aa85e`, 2026-12-01).
- **Documentation language.** `harbor_task/README.md` and `STATUS.md` are in Chinese (written by the builders); the
  ticket texts inside the tasks are in English and are rendered from `environment/ticket-src/` at image build time.
- **Not shipped, stays on hosts:** trial artifacts (submitted workspaces), desktop screenshots and screen recordings,
  verifier screenshots and files > 8 MB, the builders' `authoring/` directories (design notes, chain commits, scope
  measurements, control tables), Docker images. Every trial can be re-created from `harbor_task/` and the image
  recipe in `environment/Dockerfile`.
- **`trajectories/summary.json` vs `controls.json`:** the per-task `summary.json` that the staging script wrote on the
  hosts lists only control jobs nested in the task's job directory; the copies in this package were merged with the
  flat control jobs (`/data/cuasw/jobs/<task>-*`, `/data/cuasw/cache/harbor-jobs/<task>-*`) and the per-stage tool
  call counts (`n_tool_calls`, `n_gui_calls`, `duration_min`); `controls.json` has the same merged control list. The
  copies of `summary.json` written by the staging script on the hosts (`/data/cuasw_delivery/`) are the unmerged
  version.
- **Secrets:** before packing, every staged file was scanned for the builders' key literals and for key-like patterns
  (provider keys, tokens, bearer strings; files > 30 MB checked for literals only). All hits were reviewed and are
  false positives: fake test strings in upstream test files (`sk-ant-…01-aaaa`, `ghs_bbbb`), upstream public Firebase
  web config in Excalidraw, `AKIA…EXAMPLE` placeholders, `sk-sk` GitHub locale strings, base64 blobs in rollouts and
  wasm binaries. No credential was found and none is stored here; no NAS credential is stored anywhere in the package
  or the scripts.
- **File integrity:** the package is shipped both as the extracted tree `<name>/` and as `<name>.tar.gz` beside
  `README.md` on the NAS, with `<name>.tar.gz.sha256` (tarball checksum) and `<name>.MANIFEST.sha256` (checksum of every
  file in the tree; `sha256sum -c` from the folder that contains `<name>/`). Files in the tree are ordinary copies,
  not hard links, and may be edited or copied freely.
