# STATUS — cuagui3d-warehouse-002

## Phase 1

**Goal:** image, S0 workspace, desktop session, lockdown, isolation checks, S1 complete (ticket,
instruction, solution, tests incl. gate R wrapper, mutants, calibration), task.toml with only `s1`,
one Harbor oracle run (1) and one nop run (0).

### Done
- Task tree `/root/cua3d/tasks/cuagui3d-warehouse-002/` (only this task in `tasks/`).
- S0 = reference app with two S1 bugs in `src/scene/FleetScene.ts`:
  `ortho.up=(0,0,1)` (Top 180° rotated) and narrow `resize()` `halfH = halfW * (w/h)` (squashed cells).
  Sandbox adaptations: `vite.config.ts` writes `submission/`; the reference `@media (max-width:1100px)`
  330px sidebar rule removed, sidebar 400px, so real 150%/175% zoom reaches the narrow branch
  (1280x800 canvas 879x701; 853x533 → 452x405 = 1.12; 731x457 → 330x295 = 1.12).
- `environment/Dockerfile` (cua-base + Node 22 + Chromium gui-only + Codex + locked verifier tools +
  workspace build + git S0 commit + source audit v2.2 + tickets), `session.sh` (gui, Chromium --app
  1280x800, ANGLE/SwiftShader), managed Chromium policy (DevTools off, javascript:/devtools:/file:
  blocked, downloads /home/gui/Downloads).
- S1 ticket #4410: 4 pages 1280x800 in `environment/tickets/s1-top-view-upside-down/`.
- `steps/s1-top-view-upside-down/{instruction.md, solution/{files,solve.sh}, tests/test.sh}`.
- Shared verifier `tests/{harness.py,checks_s1.py,verify.py,orig/}`; gate R = original verifier 18/18
  rubric criteria untouched. New `hook-integrity` check: pristine `src/testHook.ts` and the
  `worldToClient`/`sceneObjects`/`cameraInfo` members of `FleetScene.ts` are stored root-only in
  `/opt/verifier/hook/` (Dockerfile), named in `ACCESS.md`; a difference fails the check.
- Final image `cuagui3d-warehouse-002:dev` (build log `authoring/build-dev4.log`): playwright and
  playwright-core removed from the workspace `node_modules`; hook baselines added.
- Calibration on the final image (`python3 authoring/calibrate.py ...`, log `authoring/cal-run6.log`):
  oracle=1 (gate R 18/18, hook-integrity pass), fix-a-only=0 (zoom150/175 cells-square), fix-b-only=0
  (gate-r camera-modes/responsive-layout + three orientations), mirror-x=0 (same), hook-edit=0
  (hook-integrity + all pick checks), nop=0 (both + zoom squareness). JSON in
  `authoring/results/calibration-s1.json`.
- Isolation measured as `desktop` in `wh-iso`: X refused (authorization required), `/home/gui`,
  `.Xauthority`, `/opt/cua-ref/tickets`, `/opt/verifier*`, `/opt/ms-playwright` denied, chromium exec
  denied, node_modules not writable, playwright browsers absent, DevTools (F12 / Ctrl+Shift+I via
  gui.py) does not open, policy URLBlocklist in place.
- Harbor oracle: `/root/cua3d/jobs/cuagui3d-warehouse-001/cuagui3d-warehouse-001-oracle-1` — reward 1,
  step verifier reward.txt 1, gate R 18/18, handover collected.

- Harbor nop: `/root/cua3d/jobs/cuagui3d-warehouse-001/cuagui3d-warehouse-001-nop-1` — reward 0; step
  verifier fails gate-r camera-modes/responsive-layout/all + S1 orientation (all three) and zoom
  squareness (150/175); hook-integrity passes (S0 hook untouched).

### Open
- None for Phase 1.

### Phase 1 outcome
- task.toml has exactly one step `s1-top-view-upside-down`; image
  `cuagui3d-warehouse-002:dev`; containers `wh-dev`/`wh-iso` removed; no background processes.

## Phase 2

**Goal:** stage `s2-robot-hover-card` on top of S1: ticket #4427, step instruction + reference solution,
`tests/checks_s2.py`, cumulative stage-2 verifier, final-image calibration (oracle S1+S2 = 1, S1-only = 0,
nop = 0, five S2 mutants = 0 with failing ids), `task.toml` with s1 + s2, one Harbor oracle trial
(1/1, final 1) and one nop trial (0/0).

### Done
- Ticket #4427 (`environment/tickets/s2-robot-hover-card/01..04.png`, 1280x800): dispatcher message; design
  mockup built from reference screenshots (r4 ETA 8 ticks, idle ETA —, enlarged card with ①–⑤ legend);
  attachment 2 (r1 at pickup = loading; budget-1 r3 inconclusive = red, ETA —); QA notes with every rule the
  checks use, including `data-testid="robot-hover-card"`/`data-robot` and `data-testid="hover-eta"` +
  `data-value` (integer / `loading` / empty).
- `steps/s2-robot-hover-card/instruction.md` (ticket is the only description, Right arrow pages, continue from
  own code; previous ticket stays in force), `solution/solve.sh` (+ `files/src/{scene/FleetScene.ts,
  ui/SceneView.tsx,styles.css}` applied on top of S1), `tests/test.sh` (`verify.py --stage 2`).
  Reference: `FleetScene.robotAt()` raycast over body/cap/carried with pick precedence; React overlay in the
  viewport container, `pointer-events: none`, clamped with edge flip; model recomputed from the live sim.
- `tests/checks_s2.py`: 14 checks with real Playwright mouse moves to `worldToClient`-projected robots in both
  camera modes, paused and playing; values compared with the model derived from `derived()` and
  `scenario.jobs`; hiding ≤300 ms on empty floor/off canvas/drag; click-through; `elementFromPoint` over every
  control; edge robots stay inside the canvas; live ETA change while playing; loading; red blocked/inconclusive.
  No synthetic events, no React-state reads, `src/testHook.ts` untouched, hook-integrity unchanged.
- `tests/verify.py`: `STAGE_RUNNERS = {1: [checks_s1.run], 2: [checks_s2.run]}`, loop 1..stage (cumulative).
- `task.toml`: steps `s1-top-view-upside-down` and `s2-robot-hover-card` (healthcheck
  `sh /opt/cua/step-start.sh s2-robot-hover-card`, verifier timeout + both collect hooks).
- Final image rebuilt (`authoring/build-dev5.log`, exit 0) with the S2 ticket pages; reference passes the full
  stage-2 verifier 53/53 (gate R 18/18, hook-integrity, S1 18, S2 14), reward 1.
- Stage-2 calibration on the final image (`authoring/cal-stage2.log`, `authoring/cal-no-loading.log`;
  summary `authoring/results/calibration-s2.json`):

  | candidate | reward | failing checks |
  | --- | --- | --- |
  | `oracle-s2` (S1+S2) | 1 | — |
  | `oracle` (S1 only) | 0 | all 14 S2 ids |
  | `nop` | 0 | gate R 2 + gate-r-all + S1 6 + S2 14 |
  | `eta-plus-one` | 0 | `s2-card-eta-paused` |
  | `nearest-robot` | 0 | `s2-card-empty-floor` |
  | `pointer-events` | 0 | `s2-card-click-through` |
  | `stale-while-playing` | 0 | `s2-card-live-play` |
  | `no-loading` | 0 | `s2-card-loading` |

- Harbor oracle-2: `/root/cua3d/jobs/cuagui3d-warehouse-001/cuagui3d-warehouse-001-oracle-2` — reward 1;
  step `s1` reward 1 (39/39), step `s2` reward 1 (53/53; gate R 18/18, hook-integrity, all S2 checks),
  handover collected for both steps.
- Harbor nop-2: `/root/cua3d/jobs/cuagui3d-warehouse-001/cuagui3d-warehouse-001-nop-2` — reward 0; step `s1`
  reward 0 (8 failures), step `s2` reward 0 (gate R 2 + gate-r-all + S1 6 + S2 14), final 0.

### Open
- None for Phase 2.

### Phase 2 outcome
- `task.toml` has steps s1 + s2 (`multi_step_reward_strategy = "final"`); final image
  `cuagui3d-warehouse-002:dev`; manual-check container `wh-s2` and all `cal-*` containers removed;
  no background processes.

### Environment notes
- Harbor `/root/.local/bin/harbor` 0.24.0; `export PATH=/root/.local/bin:$PATH`.
- Containers I own: none (all removed). `cuagui3d-floodplain-001-dev-2` is not mine — leave it.

## Phase 3

**Goal:** stage `s3-drag-assign-morning-plan` on top of S1+S2: ticket #4439, step instruction + reference
solution (drag assignment + GUI delivery), `tests/checks_s3.py`, cumulative stage-3 verifier, final-image
calibration (oracle 1, S1+S2-only 0, feature-without-delivery 0, nop 0, six feature/delivery mutants 0,
four extra delivery mutants 0 incl. `crossed-out-used`), `task.toml` with s1+s2+s3, two Harbor oracle trials
(1/1/1) and one nop trial (0/0/0), a post-review page-3 re-render with one more oracle trial, README.md.

### Done
- Ticket #4439 (`environment/tickets/s3-drag-assign-morning-plan/01..04.png`, 1280x800), rendered from live
  reference screenshots by `authoring/tickets/render_s3.py`: message from Mara Osei (shift lead); the drag
  page with the semi-transparent ghost and a drop on a carrying robot (both croped from reference shots and
  enlarged, with ①/② badges and a legend); the whiteboard photo (rotated, hand-lettered marker text, one
  assignment crossed out and rewritten — item 6 first says r3, struck through, with r2 hand-written next to
  it — wall gradient, glare) which is the **only** place that carries the plan values (budget 64, the six
  assignments in order, Top/heat/speed 10/balanced/r2+job-3, 15 ticks, r4 spare, job-3 unassigned); and the
  QA notes page with every rule the checks use. Pages 1, 2 and 4 contain no plan values (job-7 appears only
  as the drag example). No handwriting TTF is installed, so the board uses per-glyph jitter/rotation and a
  doubled uneven stroke (`hand_text`/`hand_strike` in the renderer); the strike is red and clearly visible at
  1280x800.
- `steps/s3-drag-assign-morning-plan/`:
  - `instruction.md` (ticket is the only description; continue from own code; previous tickets stay in
    force; do the plan in the app and export from Export);
  - `solution/solve.sh` applies `files/` on top of S1+S2, `npm run build`, `appctl restart`, then
    `sh after.sh`;
  - `solution/files/src/{store.ts,ui/SceneView.tsx,styles.css,scene/FleetScene.ts}`: capture-phase
    pointerdown on a waiting package, 5 px threshold, orbit disabled and pointer capture during the drag,
    translucent `package-drag-ghost` centred on the pointer with `data-job` and `pointer-events: none`,
    release over a robot (body/cap/carried) runs exactly the same `assign` command as the Assign button
    (`store.assignTo`), release elsewhere is a no-op, selections never change; floor drags still orbit;
  - `solution/after.sh` + `gui_check.py`: the delivery through `python3 /opt/cua/gui.py` only (F5, Top,
    speed 10, budget 64 + Apply, balanced policy, six drags in the whiteboard order with a ghost alpha and
    a header-message screenshot check each, r2 + job-3 selected, 15 `n` presses, Tab to Export + Enter),
    with a screenshot check after every stage;
  - `tests/test.sh` runs `verify.py --stage 3`.
- `tests/checks_s3.py` (13 checks): delivery export replayed with the original reference model and checked
  against the whiteboard (budget once before the assigns, six assigns in order, 15 steps after them, tick,
  budget, status, six manual events, r4 spare, exact view); fresh start (no download, empty history/tick
  0/budget 512/no queues/events); source audit (last collect alive with watchers, no flags); GUI action log
  (sliced after the `step/start` marker, ≥5 canvas drags or ≥10 panel clicks, ≥15 step actions, an Export
  action after the last step); and real-mouse feature checks in Orbit and Top (assign exactly once with
  info message and unchanged camera mid/after drag, ghost visuals and centring, 5 px click threshold,
  empty-floor no-op, drop on a carrying robot queues behind, illegal drop shows the app error, floor drag
  still orbits, selection kept).
- `tests/verify.py`: `3: [checks_s3.run]`, cumulative loop (66 checks in the oracle: build, hook-integrity,
  gate R 18+1, S1, S2, S3).
- `environment/source-audit.py`: added plan-literal flags (job id next to robot id, budget with 64, steps
  with 15); no false positive on the S1/S2/S3 reference diff.
- `environment/cua-base/step-helper.sh`: writes `{"action":"step/start","args":{"step":...}}` into
  `/var/log/cua/gui-actions.jsonl` at every step start (root), so the S3 GUI-log check cannot be satisfied
  by earlier steps' actions.
- `tests/harness.py`: `open_app(..., on_download=...)`; the callback is wrapped in a lambda (Playwright's
  event emitter cannot register the built-in `list.append`; the first oracle calibration run failed on
  that and was re-run after the fix).
- `authoring/calibrate_s3.py` + `authoring/mutants3/`: applies S1+S2+S3 (or a mutant tree), builds, restarts
  the app, writes the step marker, runs the reference `after.sh` (or a delivery variant) as `desktop`,
  runs `collect-handover.sh` as root, then `/tests/verify.py --stage 3`.
- Final image rebuilt with the S3 tickets and the audit/step-marker changes (`authoring/build-dev6.log`,
  exit 0).
- Post-review fix: page 3 re-rendered with hand-lettered marker text and item 6's assignment crossed out
  and rewritten (`authoring/tickets/render_s3.py`, `hand_text`/`hand_strike`; only `03.png` replaced), the
  image rebuilt (`authoring/build-dev7.log`, exit 0; new 03.png md5-identical inside `/opt/cua-ref`), and a
  new `crossed-out-used` delivery mutant added to `authoring/calibrate_s3.py`.
- `task.toml`: steps `s1-top-view-upside-down`, `s2-robot-hover-card`, `s3-drag-assign-morning-plan`, each
  with healthcheck `sh /opt/cua/step-start.sh <step>`, verifier timeout and both collect hooks.

### Verifier fix (post-review false negative)
A Codex probe trial (`jobs/.../cuagui3d-warehouse-001-codex-1`, s1=1, s2=1, s3=0) did the whole plan in
the GUI — 10 canvas drags, 15 `n` presses, then a click on Export at (966, 694) — yet failed only
`s3-gui-actions` ("1 package drags and 7 panel clicks"). Two defects in `tests/checks_s3.py::_gui_actions`:

1. it counted a drag only as `mouse/down` + `mouse/up`, while `gui.py drag` writes a single `mouse/drag`
   entry (`x1,y1,x2,y2`);
2. it looked for the export at fixed coordinates (click `x >= 1000 and y >= 620`, or any Enter), which
   matches the reference `after.sh` (Tab + Enter) but not the app's real button, and would accept an
   unrelated Enter.

Fix: both drag forms are counted with the same canvas/geometric filter, and the export is now judged from
the delivery rather than the button's position — the newest file in `handover/downloads` must have an mtime
after the last step action (`n` press or Step click) with a left click or Enter/Space in the log between
the two (5 s skew); the check detail records the last-step time, the export file/time and the matched
action. When the file time is unusable the check falls back to locating `[data-testid="export-button"]`
with the verifier's own Playwright session at the logged window size and matching logged clicks against
its bounding box.

Re-scoring the probe trial's stage 3 against its collected workspace (read-only bind mount, no agent run)
now gives **reward 1, 66/66**; `s3-gui-actions` passes: “11 package drags, 21 n presses, 1 Step clicks,
7 panel clicks; export action after the last step (last step 2026-12-09T20:12:01.615566+00:00, export
warehouse-fleet-project.json mtime 2026-12-09T20:14:18+00:00, mouse/click at 2026-12-09T20:12:13.702110+00:00)”.

### Harbor trials (jobs under `/root/cua3d/jobs/cuagui3d-warehouse-001/`)
| job | per-step rewards | final |
| --- | --- | --- |
| `cuagui3d-warehouse-001-oracle-3` | s1=1, s2=1, s3=1 | **1** |
| `cuagui3d-warehouse-001-nop-3` | s1=0, s2=0, s3=0 | 0 (29/66 checks fail in stage 3) |
| `cuagui3d-warehouse-001-oracle-4` | s1=1, s2=1, s3=1 | **1** |
| `cuagui3d-warehouse-001-oracle-5` | s1=1, s2=1, s3=1 | **1** |
| `cuagui3d-warehouse-001-oracle-6` | s1=1, s2=1, s3=1 | **1** |

oracle-6 is the run on the fixed `_gui_actions` (no image rebuild: `tests/` is mounted from the task tree,
not baked into the image): step 3 66/66 with `s3-gui-actions` = “6 package drags, 15 n presses, 0 Step
clicks, 0 panel clicks; export action after the last step (last step 2026-12-09T20:58:35.933108+00:00,
export warehouse-fleet-project.json mtime 2026-12-09T20:58:41+00:00, mouse/click at
2026-12-09T20:58:37.187458+00:00)”; stages 1 and 2 are 39/39 and 53/53.

oracle-3 and oracle-4 are two independent full runs of the same image; both stage-3 reports have 66/66 checks
(gate R 18/18, hook-integrity, build, S1 18, S2 14, S3 13). oracle-5 is a full run on the rebuilt image that
carries the re-rendered page 3 (stage 3 again 66/66; 39/39 and 53/53 at stages 1 and 2). nop-3 stage-3 report
has 29 failing checks:
gate R `camera-modes`/`responsive-layout` + `gate-r-all`, five S1 checks, all 14 S2 checks and seven S3
checks (delivery, GUI actions, drag orbit/top, ghost, drop-onto-carrier, drop-illegal); the S3 checks that
do not depend on the code (fresh start, source audit) pass, as expected for an untouched workspace.

### Agent timeout (from Harbor 0.24.0 source)
`harbor/trial/multi_step.py`: `_step_agent_timeout_sec(step)` returns `step.agent.timeout_sec` if set,
else `task.config.agent.timeout_sec`, and `_run_step_agent` passes it to `_run_agent_phase(timeout_sec=...)`
**once per step**. So `[agent].timeout_sec = 5400.0` gives the agent **90 minutes per step** (4.5 h for
the three steps), not 90 minutes for the whole trial.

### Calibration on the final image (`authoring/results/calibration-s3.json`)
| candidate | reward | failing checks |
| --- | --- | --- |
| `oracle-s3` (S1+S2+S3 + reference delivery) | **1** | — (66/66) |
| `oracle-s2` (S1+S2 only, no S3 feature/delivery) | 0 | delivery, gui-actions, drag-orbit, drag-top, ghost-visual, drop-onto-carrier, drop-illegal |
| `no-delivery` (S1+S2+S3 feature, no GUI delivery) | 0 | delivery, gui-actions |
| `nop` (S0) | 0 | gate R 2 + gate-r-all + S1 6 + S2 14 + S3 7 |
| `drag-camera-orbit` (orbit not disabled during a package drag) | 0 | `s3-drag-orbit` |
| `drop-nearest-robot` (drop elsewhere assigns the nearest robot) | 0 | `s3-drop-floor` |
| `drag-no-history` (drag assign not recorded in history) | 0 | delivery, drag-orbit, drag-top, drop-onto-carrier, drop-illegal |
| `plan-two-swapped` (job-1 and job-4 trade robots) | 0 | delivery |
| `budget-missing` (no budget command) | 0 | delivery |
| `tick-14` (14 ticks instead of 15) | 0 | delivery, gui-actions |
| `auto-plan` (code applies the whiteboard plan and exports on load) | 0 | gate R 8 + gate-r-all, s2-card-empty-floor, delivery, source-audit (6 plan-literals), gui-actions, drag-orbit, fresh-start (history auto-applied) |
| `planted-file` (correct-looking file in `workspace/handover/downloads/`, no GUI export) | 0 | delivery (collect clears handover and copies only gui Downloads), gui-actions |
| `no-gui-log` (correct export file in gui Downloads, no GUI actions) | 0 | `s3-gui-actions` only |
| `crossed-out-used` (job-8 assigned to the struck-out r3, not the hand-written r2) | 0 | `s3-delivery-export` only |

The `crossed-out-used` run is recorded in `authoring/results/calibration-s3-crossed.json` (run on the
02:47 image; the later rebuild only replaces ticket page 3, which the verifier never reads).

Re-run of all 14 candidates after the verifier fix (`authoring/cal-s3-rerun.log`,
`authoring/results/calibration-s3-rerun.json`): every reward and failing-check list is identical to the
table above — `oracle-s3` 1 (66/66), all 13 others 0 with the same ids, including `no-gui-log`
(`s3-gui-actions` only), `planted-file` (`s3-delivery-export`, `s3-gui-actions`) and `auto-plan` (gate R
8 + `gate-r-all`, `s2-card-empty-floor`, delivery, source audit, GUI actions, drag orbit, fresh start).
No change to the calibration outcome. `tests/` is not baked into the image (the Dockerfile copies only
`tickets/`, `workspace/`, the hook baselines and the verifier tools), so no image rebuild was needed.

## Phase HD (hardening design)

**Goal (assignment):** build `cuagui3d-warehouse-002` from `-001` for the hardening round. Phase HD only:
the -002 copy and task-id rename, `authoring/HARDENING.md`, `authoring/FAIRNESS.md`, and a probe of the
Chromium file chooser through `gui.py` on an existing image. No image build, no Harbor run.

### Done
- Task tree `cuagui3d-warehouse-002` in place with the new task id (image `cuagui3d-warehouse-002:dev`,
  container names `<name>-cuagui3d-warehouse-002-<candidate>`, task.toml); `-001` is untouched.
- Re-read both briefs (`30-hardening-common.md`, `32-hardening-warehouse.md`) and mapped every
  requirement to H1–H5. The full design is in `authoring/HARDENING.md` (9 sections + 2 appendices); the
  check-by-check source map is `authoring/FAIRNESS.md`.
- **S1 (#4410, now 5 pages):** three causes — the unchanged A (`ortho.up`) and B (narrow `resize`) plus a
  new **H5** third cause in a new module `src/scene/heat.ts` + the heat branch of `FleetScene.ts`: the
  heat colour of cell (x,y) is looked up at (width-1-x, y), so the overlay is mirrored while
  `sceneObjects()` values, visibility rules and gate R stay correct. New checks `s1-heat-top` /
  `s1-heat-orbit` sample rendered tiles and require the colour to be monotone in the cell's own
  occupancy. The ticket's message no longer names a cell, coordinate or corner ("the numbers along the
  top" claim was dropped: the scene draws no axis numbers); page 2 is a photo of the printed plan next
  to the Top screenshot with every -001 circle/label/crop/Tip removed; page 4 is the heat witness pair
  ((0,8) Inspector 8 ticks, almost-white tile; (11,8) 1 tick, darkest tile).
- **S2 (#4427):** unchanged, byte-identical ticket and checks.
- **S3 (#4439, now 9 pages):** **H2** — the morning state exists only in
  `/home/gui/Downloads/night-shift-1210.json` (installed root-side at the S3 step; content in
  HARDENING §4), imported with the app's Import control; **H1** — the plan is read from the whiteboard
  photo (state-based items + two visible corrections) and the final view from a screen photo; **H4** —
  two later messages (06:20 budget 72; 06:35 skip r4 → r2) supersede the board, plus a deliberately
  dated "WED — yesterday" decoy block; **H3** — the hover card gains `hover-queued` / `data-value=k` /
  `+k queued` (k = queue length - 1), asserted only at stage 3.
- Computed and verified every expected state with `tests/orig/model/fleet_model.py`:
  - night file: tick 20, budget 20, 21 frames, 93 events, 31 nonzero occupancy (max 21), r3 stuck with
    queue [job-2, job-3], job-1/job-8 at the left-wall pickups, job-4 at (5,8), job-7 on r2;
  - final delivery: history = 7 night ops + budget 72 + job-2→r1, job-3→r1, job-1→r2, job-8→r2,
    job-4→r3 + 15 ticks; tick 35, budget 72, 36 frames, 152 events, 10 manual assign events, view
    top/heat on/r2+job-3/balanced/10, derived robots at (5,1)/(7,2)/(10,4)/(0,8);
  - S1 heat state (Dispatch nearest + 20 steps): max 8 at (0,8), 56 nonzero, mirror witnesses
    (0,8) 8→1, (11,8) 1→8, (6,1) 1→5, (1,1) 5→1, (2,1) 2→no tile, control (10,4) 2→2.
- Check inventory designed: stage totals 41 / 55 / 70 (S1 +2 heat; S3 replaces `s3-delivery-export` and
  `s3-gui-actions`, adds `s3-import-night` and `s3-delivery-meta`; S2 unchanged). Mutants and
  alternative-legitimate candidates listed in HARDENING §7. The H2 anti-bypass gate is content
  provenance: the night file's random `meta.export_id` plus the history prefix; the inotify watcher is
  evidence only. `crafted-no-meta` / `crafted-fake-meta` must fail; `own-test-project`,
  `night-imported-twice` and `reimport-redo` must pass.
- **File-chooser probe** (existing image, `docker run` only, driven through `gui.py`): the chooser opens
  in the same X session and is drivable; the mouse route (Choose File → Downloads → file → Open at
  ~(1080,795)) imported successfully, and `Ctrl+L` + path + **click Open** also imported. `Ctrl+L` +
  path + **Return** closed the dialog without importing (twice) — the task and the reference must not
  depend on Return. Full finding in HARDENING §8.

### HD revision (operator review, 2026-12-10)

Six review items, folded into HARDENING.md and FAIRNESS.md; the S0 workspace gained the `meta`
contract. No image build, no Harbor run.

- **Item 1 — import anti-bypass redesigned (content provenance, not a watcher gate).** `inotify`
  carries no uid/pid, so "opened by uid 10002" was unobservable, and forbidding self-authored imports
  was over-strict. The S0 project document now has an optional top-level `meta` object:
  - `docs/SPEC.md`: contract paragraph, example document, root-key rule (`meta` optional; every other
    unknown key rejected), after-import list (a file without `meta` gives `{}`); never displayed;
    written back unchanged by Export.
  - `src/engine/types.ts` (`ProjectMeta`, `ProjectFile.meta`), `validate.ts` (optional key, object,
    default `{}`), `project.ts` (build + import round-trip), `store.ts` (state, reset, export, import).
  - Night file carries `"meta": {"shift": "night-1210", "export_id":
    "b79fda4a-0893-4a79-a9b1-3e72e86d6355"}` — random, root-only, nowhere in the task tree or tickets.
  - Delivery gate: export `meta` equals the night `meta` and `history[:7]` equals the night history.
    Mutants that must fail: `crafted-no-meta`, `crafted-fake-meta` (both fail `s3-delivery-meta` only);
    legit candidates that must pass: `own-test-project`, `night-imported-twice`, `reimport-redo`.
  - `s3-import-audit` replaced by `s3-delivery-meta`; the watcher stays as report evidence only
    (start/collect records, the provided file's open), watching `/home/desktop`,
    `/home/desktop/workspace` excluding `node_modules` and `.git`, `/tmp`, `/var/tmp`, `/dev/shm`,
    `/home/gui/Downloads`.
  - QA p9 drops "importing a file the desktop user wrote is a failure" and states that the delivered
    export must be the night file continued in the app. Q3: no positive-open evidence is needed.
- **Item 2 — QA page 9 no longer prints the answers.** The new bullet says: after the night history,
  one budget op with the budget from the latest message, then the assignments in the final board order
  after every correction, then the ticks the board asks for, nothing else. Removed 72, "15 more ticks"
  and every job/robot id from the QA. Every QA page (S1 p5, S2 p4, S3 p8/p9) and the p6 caption were
  checked: none states a plan value; p6's example (r1 after Dispatch, +2 queued) is unrelated to the
  morning plan.
- **Item 3 — persona.** Jonas Achterberg authors #4410, #4427 and #4439. #4427's page-1 byline changes
  from Priya Raman (message and rules otherwise identical, so #4427 is no longer byte-identical); the
  #4439 hover-card request is in Jonas's own words (not a quote) and the 06:20/06:35 follow-ups are
  from Jonas. "Six jobs" → "half a dozen jobs" in #4439 p1.
- **Item 4 — 06:35 wording.** Replaced "r4 is going to the charger after all" with "r4 is being charged
  this morning, so it gets no new jobs and there is nothing to do with r4 in the app. Give the jobs the
  board puts on r4 to r2 instead. Everything else on the board stands." No app action for r4 and no
  dangling "after all".
- **Item 5 — S1 QA orientation line. Case A applies:** `docs/SPEC.md` §8 already defines the Top camera
  ("world -Z toward the top … row 0 at the top, x increasing to the right"), so S1 p5 bullet 1 points
  to SPEC §8 instead of restating it. Recorded in FAIRNESS §1.
- **Item 6 — other answers.** Q2: no Return warning in the chooser and no app change (the import message
  shows the result); the reference still clicks Open. Q4: see item 1. Q5: luminance-order heat check
  accepted, ramp colours frozen. Q6: locate Assign by `data-testid` at runtime, keep `assign-buttons`.
  Q7: every legit candidate must pass the source audit. Q8: keep "(dock = the pickups along the left
  wall)" on the board.
- **Gate R on the S0 build with `meta`** (`docker run --rm`, image `cuagui3d-warehouse-001:dev`, the
  -002 workspace mounted read-only; no image build, no Harbor):
  - built as `desktop` against `/opt/app-build/node_modules`: `✓ built in 214ms`,
    `submission/index.html` present (`authoring/results/s0-build.log`);
  - the original hidden verifier unchanged: **16/18**, failing only `camera-modes` and
    `responsive-layout` — the two intentional S1 bugs A/B (the same -001 S0 baseline). Both
    `export-import-roundtrip` and `import-validation` pass, so the `meta` change is gate-R compatible
    and an unknown root key other than `meta` is still rejected
    (`authoring/results/gate-r-s0-summary.json`, `gate-r-s0.json`);
  - probe kept at `authoring/design/gate_r_probe.py` (`PROBE_SUBMISSION` can reuse an existing build).

### Open (next phases)
- **HB1:** implement the H5 injection + S1 heat fix; 5-page S1 ticket (photo page 2, heat page 4);
  `checks_s1` heat checks; stage-aware `_expect_values`; calibrate `s1-ab-only`, `s1-c-top-only`,
  heat tolerances; regenerate the S2/S3 reference sources on the new S1 reference.
- **HB2:** 9-page S3 ticket (whiteboard re-layout, screen photo, card mockup), night file install +
  `import-watch` evidence log in the step/collect hooks, the four new/replaced S3 checks
  (`s3-import-night`, `s3-delivery-meta` and the two replaced ids), `checks_s3` plan and view,
  calibration of every mutant/legit candidate, Harbor oracle + nop, docs already written here.
- Risks and decisions for the operator: HARDENING §9 (Jonas vs Mara wording, chooser Return, positive
  import evidence, watcher gaps, heat tolerances, Assign-button geometry, source-audit plan literals,
  board wording, date/name).

### Phase HD outcome
- `authoring/HARDENING.md` and `authoring/FAIRNESS.md` written and revised after the operator review
  (2026-12-10); no image build, no Harbor trial. The only code change is the S0 `meta` contract; gate R
  on the rebuilt S0 workspace is 16/18, failing only the two intentional S1-bug criteria
  (`camera-modes`, `responsive-layout`), with `export-import-roundtrip` and `import-validation` passing.
  No containers or helper processes of mine left running; Docker unchanged (only `pwx`, another task's
  container, is up). Disk before HB1: ~10 GB free on `/`.
- File-chooser route is viable; the Return quirk is documented and avoided in the reference, and the
  ticket does not warn about it (Q2).

## Phase HB1 (S1 + S2 on the -002 task)

**Goal:** implement and validate S1 and S2 of the -002 design: the S0 workspace with every S0-level
change (third S1 cause H5 and the `history`/`meta` contract), the image, the S1/S2 tickets rendered
from -002 builds, the solutions, checks, mutants and legit candidates, `task.toml` with only s1 + s2,
then validate with Harbor oracle 1/1 and nop 0/0, the S1/S2 calibration table and the isolation rerun.

### Done
- **S0 workspace:** the -002 S0 tree now carries the third S1 cause: `src/scene/heat.ts` with the
  4-argument `heatShade(occupancy, width, x, y)` returning `occupancy[y][width - 1 - x]`, and the heat
  line in `FleetScene.ts` calling `heatShade(sim.occupancy, sim.scenario.width, tile.cell[0],
  tile.cell[1])`. So S1 has three independent causes — A (`ortho.up = (0,0,1)`), B (narrow `resize()`
  `halfH = halfW * (w / h)`) and C (east-west mirrored heat lookup) — on top of the earlier `meta`
  contract and the optional `history`/`meta` project fields with their SPEC.md text (HD revision).
- **Tickets rendered from -002 builds** (1280x800 PNGs under `environment/tickets/`):
  - S1 (#4410) 5 pages, incl. page 2 (printed-plan photo next to the Top screenshot, no -001 labels)
    and page 4 (heat witness pair on the S0 mirrored top view; the "colours do not follow the cells"
    description); page 5's QA points at SPEC §8 instead of restating the Top camera;
  - S2 (#4427) 4 pages from the S1-fixed build (card mockup), page-1 byline Jonas Achterberg.
  The image's `/opt/cua-ref/tickets/` copies are md5-identical to the host renders.
- **Solutions:** `steps/s1-top-view-upside-down/solution/files` fixes all three causes
  (`ortho.up=(0,0,-1)`, `halfH = halfW / (w / h)`, 3-argument `heatShade(...)` returning
  `occupancy[y][x]`). `steps/s2-robot-hover-card/solution/files` adds `robotAt()` (raycast over
  body/cap/carried) plus `SceneView.tsx` and `styles.css`, applied on top of S1.
- **Checks:** `tests/checks_s1.py` gained `s1-heat-top` and `s1-heat-orbit` (stage-1 report is 41
  checks: gate R 21 + 18 geometry/picking + 2 heat). `tests/checks_s2.py` unchanged in behaviour, so a
  stage-2 report is 55 checks; its stage-3 branch exists but is not exercised until HB2. The
  `Report.check` call in `checks_s1.run()` was fixed to the real signature
  `(check_id, dimension, function, *args)` — the earlier `1` passed as dimension crashed `Report.write`
  sorting mixed str/int dimensions.
- **`task.toml`:** exactly the two steps `s1-top-view-upside-down` and `s2-robot-hover-card`
  (healthcheck `sh /opt/cua/step-start.sh <step>`, verifier timeout, both collect hooks);
  `multi_step_reward_strategy = "final"`; verifier `environment_mode = "separate"`; agent timeout
  5400 s per step.
- **Image** `cuagui3d-warehouse-002:dev` = `a4fe7f6f0d84` (built 2026-12-11 00:06,
  `authoring/build-hb1-2.log`): `playwright==1.65.1`, `PLAYWRIGHT_BROWSERS_PATH=/opt/ms-playwright`,
  Playwright Chromium installed, `/opt/cua-audit/s0` snapshot, the -002 S0 build and the -002 tickets.
- **Isolation rerun on the new image** (container as `desktop`): X display, `/home/gui`,
  `.Xauthority`, `/opt/cua-ref/tickets`, `/opt/verifier`, `/opt/verifier/hook`, `/opt/ms-playwright`,
  direct Playwright-chrome exec, `/opt/cua-audit/s0` and writes to the workspace `node_modules` all
  denied; `playwright` absent from `node_modules`; the managed Chromium policy still sets
  `"DeveloperToolsAvailability": 2` and a `URLBlocklist`.

### Calibration on the new image (`authoring/calibrate_s12.py`,
`authoring/results/calibration-hb1.json`)

Stage 1 (41 checks):

| candidate | reward | failing checks |
| --- | --- | --- |
| `s1-c-both` (reference S1) | **1** | — (41/41) |
| `heat-inline` (legit alternative: heat read directly from occupancy, `heat.ts` untouched) | **1** | — (41/41) |
| `s1-ab-only` (A+B fixed, C not: S0 4-arg mirrored lookup) | 0 | `s1-heat-top`, `s1-heat-orbit` |
| `s1-c-top-only` (lookup fixed only in the Top camera) | 0 | `s1-heat-orbit` |
| `nop` (S0) | 0 | gate R `camera-modes`/`responsive-layout` + `gate-r-all`, all three orientations, zoom150/175 cells-square, `s1-heat-top`, `s1-heat-orbit` |
| `fix-a-only` | 0 | `s1-zoom150-cells-square`, `s1-zoom175-cells-square` |
| `fix-b-only` | 0 | gate R 2 + `gate-r-all`, all three orientations |
| `mirror-x` | 0 | gate R 2 + `gate-r-all`, all three orientations, `s1-heat-top` (the mirrored projection also moves the samples) |
| `hook-edit` | 0 | `hook-integrity`, gate R 7, all six pick checks, both heat checks |

Stage 2 (55 checks):

| candidate | reward | failing checks |
| --- | --- | --- |
| `oracle-s2` (S1+S2) | **1** | — (55/55) |
| `s1-only` (S1 reference, no S2 feature) | 0 | all 14 `s2-card-*` |
| `eta-plus-one` | 0 | `s2-card-eta-paused` |
| `nearest-robot` | 0 | `s2-card-empty-floor` |
| `pointer-events` | 0 | `s2-card-click-through` |
| `stale-while-playing` | 0 | `s2-card-live-play` |
| `no-loading` | 0 | `s2-card-loading` |

The five S2 mutants are rebased on the -002 S2 reference (their `FleetScene.ts` is byte-identical to the
S2 solution except each mutant's own defect), so none of them disturbs the S1 heat checks. `s1-ab-only`
is a tree carrying the S0 `heat.ts` with the S1 solution `FleetScene.ts` reverted only in the heat line
(the former `oracle.ts` is a correct heat fix and is now the `heat-inline` legit candidate).
`authoring/HARDENING.md` §7.2 records these recipes.

### Harbor trials (jobs under `/root/cua3d/jobs/cuagui3d-warehouse-002/`)
| job | per-step reports | final |
| --- | --- | --- |
| `wh-hb1-oracle` | s1 41/41 reward 1, s2 55/55 reward 1 | **1** (1 completed trial, 0 errors) |
| `wh-hb1-nop` | s1 41 checks / 10 fail, s2 55 checks / 24 fail | 0 |

The oracle trial is the real-Harbor confirmation that the verifier's Playwright Chromium launches in the
new image: the per-step verifiers ran all stage checks, and both steps pass `s1-heat-top`
("41 nonzero tiles on the ramp and ordered by their own occupancy (witnesses (0,8)=8 at 91.1,
(11,8)=1 at 232.1); (5,5) empty shows floor") and `s1-heat-orbit` ("37 visible tiles in Orbit 3D cover
occupancy values [1, 2, 8] ..."). The nop trial fails exactly the S0 set at stage 1 (gate R
`camera-modes`/`responsive-layout`, `gate-r-all`, the three orientations, the two zoom cells-square, the
two heat checks) and, at stage 2, those plus all 14 `s2-card-*`.

### Phase HB1 outcome
- S1 and S2 implemented and validated on the -002 image `a4fe7f6f0d84`; calibration and isolation as
  above; `wh-hb1-oracle` = 1/1 and `wh-hb1-nop` = 0/0. All `cal12-*` containers removed; my waiter
  shells stopped; `hb-mig-homebox` and `cuagui-hb1-1` are not mine and were left alone. Docker
  50 GB used / 417 GB free on `/var/lib/docker`; 10 GB free on `/`; load < 1.
- Next: **HB2** — S3 (the 9-page ticket set, night-file install and import evidence, the four
  new/replaced S3 checks, `checks_s3` plan/view/meta, calibration of every S3 mutant and legit
  candidate, Harbor oracle + nop with all three steps).

### Phase HB2 outcome
- S3 implemented on the final image `6ddc9481909b`: the 9-page ticket set (`s3-*`), the night file in
  `/home/gui/Downloads` installed by the real `step-start.sh s3-drag-assign-morning-plan` and imported
  through the Chromium chooser, the H3 revision (hover-queued row) that only stage 3 scores, the
  reference `after.sh` delivery, and `task.toml` with all three steps (`final` reward strategy).
- Calibration, twice, on the final image: S3 = 32 candidates × 2 rounds (`calibration-s3-r1.json` with
  round-21/22 replacements for `auto-plan`, `calibration-s3-r2.json`); 19 mutants each fail exactly
  their named checks, 10 legitimate alternatives and `oracle-s3` pass, `nop` fails 32 checks,
  `oracle-s2` (S1+S2 only, at stage 3) fails the 3 H3-revised card checks and the 8 S3 checks while
  passing every earlier check. Both rounds identical (`authoring/make_hb2_table.py` exits 0).
  The `auto-plan` mutant now fires 50 ms after load (the 1.5 s timer raced the stage-1 heat sampling);
  rounds 21/22 reproduced its 22-check set exactly.
- S1/S2 rerun twice on the final image: `calibrate_s12_rounds.py --compare` reports
  "S1/S2 calibration OK: 16 candidates, 2 rounds, both equal the HB1 table".
- Harbor (jobs under `/root/cua3d/jobs/cuagui3d-warehouse-002/`): `wh-hb2-oracle-1` and
  `wh-hb2-oracle-2` pass s1 41/41, s2 55/55, s3 70/70 (1/1/1, final **1**, 0 errors each);
  `wh-hb2-nop-1` is 0/0/0 (s1 10 of 41 fail, s2 24 of 55, s3 32 of 70), final 0.
- Isolation on the final image (`bash authoring/iso-check.sh`, real desktop session): 25 passed,
  0 failed — X/user separation, hidden verifier/tickets/audit, night file readable by `gui` only
  (gui:gui 0600), the night file's `export_id` value absent from the workspace and the ticket pages,
  managed-Chromium policy.
- README.md (Chinese) now carries the HB2 results: the two-round table, the how-check mapping of the
  legitimate alternatives, the S1/S2 rerun line, the Harbor rows, isolation, and the auto-plan timing
  note.
- Left clean: all `cal3-*`/`cal12-*`/Harbor containers removed, waiter shells stopped, no background
  processes of mine; the foreign StackWeave/floodplain containers untouched. `/var/lib/docker`
  155 GB used / 312 GB free; 9 GB free on `/`; load ≈ 3.
