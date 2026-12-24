# cuagui3d-floodplain-002 — status

`cuagui3d-floodplain-002` is the hardening-round copy of `cuagui3d-floodplain-001` (three strong-GUI
steps: `s1-click-picks-wrong-cell` #7301, `s2-depth-bands` #7314, `s3-saved-view-levee-plan` #7322,
`multi_step_reward_strategy = "final"`). -001 is untouched; this tree is a `cp -a` with the task id
renamed. Task root `/root/cua3d/tasks/cuagui3d-floodplain-002`; jobs go to
`/root/cua3d/jobs/cuagui3d-floodplain-002/`; dev image `cuagui3d-floodplain-002:dev`.

**Current phase: HB3 complete.** S1, S2 and S3 implemented; `task.toml` has all three steps
(`stages = 3`); the image is `8ce499a48c9e` (rebuilt after the HB3 verifier fix; only `tests/`
changed, which is not baked into the image). S3 calibration pass 1 (27 candidates) and pass 2 (27
candidates) are complete: `summarize.py --compare` reports **"27 candidates compared, 0
differences"** (`authoring/cal/compare_hb3_s3.txt`). Harbor on the rebuilt image: oracle
`cuagui3d-floodplain-002-hb3-oracle-1` 1/1/1 and nop `cuagui3d-floodplain-002-hb3-nop-1` 0/0/0, both
0 exceptions. Isolation 11/11 from HB2 still applies: the Dockerfile and workspace did not change in
HB3. README carries the Chinese episode description and the validation tables.

## Done — HB1 (S1, S2)

- S1: 5-page ticket #7301 (page 1 names only cause A; causes B and C appear only in attachment
  screenshots), third injected defect C in `ProfileChart.svelte` (the `rect.sel` outline uses the
  transposed coordinate), 13 checks including `s1-profile-highlight` on both axes.
- S2: 4-page ticket #7314 with no hex/rgb/colour values (220×120 swatches, thresholds in words,
  ±3 per channel in QA), 21 cumulative checks; `s2-legend-bands` per-channel ±3; the stage-3
  four-band table exists but is dormant at stage 2.
- S1/S2 solutions, mutants and legitimate candidates; deviations (`fix_b_only` failing 8 click
  checks; `colours_eyeballed` caught only by the legend check) documented in README.

## Done — HB2 (S3)

- **Ticket #7322, 7 pages** rendered after the final solution files and before the image build
  (host and image pages md5-match): Tuesday message (two tasks + the project file in Downloads),
  camera-bar mockup, canvas-only target view (`Orbit right ×4 → Tilt down ×1 → Zoom in ×2`), the
  whiteboard against last week's plan, the Wednesday 11:05 four-band revision (H3), the Thursday
  16:40 corrections (gap moves north one cell; row 11 column 6 cell dropped), QA notes. Superseded
  content carries visible markers (`Tue (old)`, struck cells); "the latest page wins".
- **H2 provided file**: `riverbend-plan-w49.json` (gui:gui 0600, 24776 B, sha256
  `fe25db1e…7862a`) is installed into `/home/gui/Downloads` by `step-start.sh` at S3 start and must
  be imported through the app's own Import button and the Chromium chooser. The verifier, the
  host copy under `tests/fixtures/` and `/opt/cua/s3-fixture/` are byte-identical.
- **H3 rule revision**: stage 3 uses four bands — `1 wu` d≤1 `#a9d6f5`, `2 wu` 1<d≤2 `#4a90d9`,
  `3 wu` 2<d≤3 `#0b3f8f`, `4+ wu` d>3 `#6a1b9a`; new `s2-december-bands` reads depth 4 and 3
  samples from the imported project at tick 3 → 6.
- **S3 solution** (`solution/apply.py` four bands + `solution/after.sh` delivery driven entirely
  through `python3 /opt/cua/gui.py`): Reset view, target pose, Save view / Saved view, Import via
  the chooser, scenario B, 4 barrier toggles, select (5,6), Step ×5, column profile, Export JSON.
- **Stage 3 = 34 checks**: 4 gates + 9 S1 + 9 S2 (8 + `s2-december-bands`) + 7 S3 feature checks
  (`s3-saved-view-fresh-profile/-buttons/-after-drag/-after-reload/-stored-target/-layout`,
  `s3-fresh-start`) + 5 delivery checks (`s3-delivery-saved-view`, `s3-delivery-export`,
  `s3-import-evidence`, `s3-source-audit`, `s3-gui-action-log`). `s3-import-evidence` fails only
  if the export's `history` does not start with the three provided records; the watcher is
  report-only. `s3-gui-action-log` uses the count rule (≥4 barrier toggles after scenario B is
  selected, export mtime not before the last state change, a click/Enter between them).
- **Calibration, two identical passes** (`summarize.py --compare`, 0 differences each): S1 12
  candidates, S2 13, S3 24. S3: oracle and `renamed-key-ok` 34/34; all five legitimate delivery
  alternatives 34/34 (`legit_order_swapped`, `legit_toggle_on_off`, `legit_typed_chooser`,
  `legit_import_twice`, `legit_explore_clicks`); each mutant fails exactly its named checks
  (`pose_off` → saved-view delivery, `one_barrier_wrong`/`export_a_active` → export,
  `target_not_restored` → stored-target, `buttons_overflow` → layout, `seed_on_load` /
  `saved_in_memory` → saved-view feature set, `other-key-write`/`no_gui_log`/`four_band_boundary_wrong`/
  `december_not_imported`/`s2_rule_not_revised` → their checks); `nop` 3/34 (calibration driver
  skips the collect hook when there is no delivery); `s1s2_only` 17/34 by H3 design.
- **Harbor on the final image**:
  - `cuagui3d-floodplain-002-hb2-oracle-1` — s1 13/13, s2 21/21, s3 34/34, mean 1.000, 0
    exceptions, 7m42s.
  - `cuagui3d-floodplain-002-hb2-oracle-2` — s1 13/13, s2 21/21, s3 34/34, mean 1.000, 0
    exceptions, 7m18s.
  - `cuagui3d-floodplain-002-hb2-nop-1` — s1 3/13, s2 3/21, s3 4/34, mean 0.000, 0 exceptions,
    8m11s. The extra stage-3 check versus the calibration nop is `s3-source-audit` (a real run
    collects `handover/`; the untouched workspace has no source changes to flag).
- **Isolation** on the final image (`docker run` of `cuagui3d-floodplain-002:dev`,
  `authoring/cal/isolation.sh`): 11/11 PASS — X unreachable as desktop, tickets/gui home/verifier
  files/pw-browsers unreadable, Chromium not executable, no Playwright in the workspace,
  `node_modules` read-only, codex and `gui.py` work, lockdown policy installed.

## Done — HB3 (S3 saved-view locator: verifier false negative)

- **Bug, found by the Codex probe run 2** (`cuagui3d-floodplain-002-codex-2`, s1/s2/s3 = 1/1/0).
  All seven S3 F checks failed with the same message: `the Camera bar has no single Save view
  button (btn-save-view)`. Codex built `<button data-testid="btn-view-save">Save view</button>`,
  following the S0 camera bar's own `btn-view-reset`. Neither `btn-save-view` nor `btn-saved-view`
  appears in the step instruction, ACCESS.md or any ticket page, and all five S3 delivery checks
  passed. The check asserted a test id on an element the agent designs — a verifier bug, not an
  agent failure.
- **Fix** (`tests/checks_s3.py`): locate the two buttons by role and exact accessible name inside
  the Camera bar. `_camera_bar(page)` anchors on the single `button[name="Reset view"]` (S0) and
  takes its nearest `role="toolbar"` ancestor (fallback `.camera-bar`); `_buttons(page)` uses
  `bar.get_by_role("button", name=..., exact=True)` for "Save view" and "Saved view" and requires
  exactly one match per name. `_labels`, `_save_click`, `_restore_click`,
  `check_saved_view_buttons`, `check_fresh_start`, `LAYOUT_JS` and `check_saved_view_layout` all go
  through it; `LAYOUT_JS` counts the buttons by exact text inside the bar and reports count, rect,
  `disabled` and visibility, and the layout/disabled assertions key on the names.
- **Locator audit** (every test id, class and DOM structure in `tests/`, all three stages). Only the
  two S3 button ids did not exist at S0 and are stated nowhere; every other locator exists at S0
  (Gate-R's included). No S1 or S2 locator changed, so their HB2 double-run tables stand and were
  not rerun.

  | locator | exists at S0 | stated | action |
  |---|---|---|---|
  | `scene-canvas` | yes | S0 `Viewport.svelte:39` | keep |
  | `section[aria-label="3D terrain view"]` | yes | S0 `Viewport.svelte:35` | keep |
  | Camera bar (`role="toolbar"`, `aria-label="Camera controls"`, `.camera-bar`) | yes | S0 `Viewport.svelte:44` | keep; S3 anchor/fallback |
  | `btn-orbit-left/-right`, `btn-tilt-up/-down`, `btn-zoom-in/-out`, `btn-view-reset` | yes | S0 `Viewport.svelte:46-52` | keep; "Reset view" also the bar anchor |
  | `sel-row` / `sel-col` / `sel-depth` | yes | S0 `InspectorPanel.svelte:47-50` | keep |
  | `profile-chart`, `profile-cell` (+`data-row`/`data-col`/`data-selected`) | yes | S0 `ProfileChart.svelte:63,75-80` | keep |
  | `.sel` highlight rect | yes | S0 `ProfileChart.svelte:106` | keep |
  | `profile-axis-row` / `profile-axis-column` | yes | S0 `ProfileChart.svelte:48,57` | keep |
  | `import-input` / `import-error` | yes | S0 `ProjectPanel.svelte:25,30` | keep |
  | `scenario-radio-A` / `scenario-radio-B` | yes | S0 `ScenarioPanel.svelte:30` | keep |
  | `btn-toggle-barrier` | yes | S0 `ScenarioPanel.svelte:39` | keep |
  | `goto-row` / `goto-col` / `btn-goto` | yes | S0 `InspectorPanel.svelte:41-43` | keep |
  | `btn-export` | yes | S0 `ProjectPanel.svelte:22` | keep |
  | `btn-step` / `btn-reset` | yes | S0 `SimulationPanel.svelte:19,27` | keep |
  | `aside` | yes | S0 `App.svelte:38` | keep |
  | Gate-R: `pulse-item`, `ledger-row`, `profile-cell`, `compare-cell`, `scene-canvas` | yes | S0 `PulsePanel:30`, `LedgerPanel:54`, `ProfileChart:75`, `ScenarioPanel:57`, `Viewport:39` | keep |
  | `btn-save-view` / `btn-saved-view` | **no** | nowhere (instruction, ACCESS.md, tickets) | **removed** → role + exact name in the Camera bar |
  | visible labels "Save view" / "Saved view" | — (agent-designed) | `steps/s3-.../instruction.md:7`, ticket #7322 page 2 | now the locator (exactly one each) |

- **New legitimate candidates** (both passes: all 34/34): `legit_btn_codex_ids`
  (`data-testid="btn-view-save"` / `"btn-view-saved"`, exactly as Codex built it), `legit_btn_noid`
  (no data-testid at all) and `legit_btn_swapped` (Saved view first, Save view wrapped to a second
  row; the delivery variant clicks the buttons at their new coordinates).
- **Calibration, two passes, 0 differences** (27 candidates; `summarize.py --compare
  authoring/cal/results_hb3_s3 authoring/cal/results_hb3_s3_pass2` → "27 candidates compared, 0
  differences", saved in `authoring/cal/compare_hb3_s3.txt`): the 22 earlier candidates keep their
  HB2 results — oracle 34/34, every mutant still fails exactly its named checks (`buttons_overflow`
  → only `s3-saved-view-layout`; `pose_off` → saved-view delivery; `one_barrier_wrong`/
  `export_a_active` → export; `target_not_restored` → stored-target; `seed_on_load`/
  `saved_in_memory` → saved-view feature set; `other-key-write`/`no_gui_log`/
  `four_band_boundary_wrong`/`december_not_imported`/`s2_rule_not_revised` → their checks), `nop`
  3/34 and `s1s2_only` 17/34 by design — plus the three new legitimate builds 34/34; the five
  earlier legitimate delivery alternatives stay 34/34.
- **Harbor on the rebuilt image** `8ce499a48c9e` (Harbor builds the task image from `environment/`,
  which is byte-identical to that image: the HB3 change is only in `tests/`, not in the build context;
  `environment/` has no file newer than the 15:48 build):
  - `cuagui3d-floodplain-002-hb3-oracle-1` — trial `cuagui3d-floodplain-002__798Qav7`, s1 13/13,
    s2 21/21, s3 34/34, mean 1.000, 0 exceptions, 7m12s (19:05:30→19:12:42).
  - `cuagui3d-floodplain-002-hb3-nop-1` — trial `cuagui3d-floodplain-002__RePx2uk`, s1 3/13,
    s2 3/21, s3 4/34, mean 0.000, 0 exceptions, 8m14s (19:16:40→19:24:54). The extra stage-3
    check versus the calibration nop is `s3-source-audit`, as in HB2 (a real run collects
    `handover/`; the untouched workspace has no source changes to flag).
  - Reports: `steps/<step>/verifier/report.json` under each job directory in
    `/root/cua3d/jobs/cuagui3d-floodplain-002/`.

## Open risks

- **Verifier Chromium launch — confirmed again in HB2.** Both oracle trials passed every browser
  check including the seven saved-view checks, the 8 S1 clicks, `s1-profile-highlight`, the pixel
  checks and `s2-december-bands`; keep this in mind if the base image changes.
- `colours_eyeballed` is caught only by `s2-legend-bands`; do not quote `s2-rendered-pixels` as a
  colour-tolerance check.
- The S2 stage keeps the three-band rule and S3 revises it: unchanged S2 code must pass S2 and fail
  S3 via the stage-aware table and `s2-december-bands` (verified by `s1s2_only` and
  `s2_rule_not_revised`).
- Calibration candidates without a delivery (`nop`, `s1s2_only`, `auto_plan`) fail
  `s3-source-audit` only because the collect hook is skipped; a real Harbor nop collects and passes
  that check (4/34). Documented in README “已知限制”.
- `s3-gui-action-log`'s measurement band is the 1280×800 scenario-B radio/label region measured on
  the oracle build (x 796–1003, y 543–789); candidates never clicking scenario B have all toggles
  counted.
- Chooser coordinates depend on Chromium's default GTK dialog; the reference uses
  neutral-click/Home/Downloads/Open and `legit_typed_chooser` passes via Ctrl+L.
- Target-pose uniqueness covers ≤9 presses; the closest of 939 poses differs by mean abs
  19.322/255, no accidental 7-press match.
- Host rules: before every `docker build` / `harbor run`, check load < 24, ≥24 GB free RAM, ≤8
  running containers, `/var/lib/docker` ≥ 40 GB free, `/` ≥ 6 GB free; at most two Harbor trials
  at a time; no background processes left when stopping.
