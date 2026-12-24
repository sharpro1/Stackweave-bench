# STATUS — cuagui-nowen-001

Build date 2026-12-21. Task root `/data/cuasw/tasks/cuagui-nowen-001`.
Working mode: autonomous continuous (addendum v3 §1 / cont-common.md); all decisions
recorded below; results only from finished runs with evidence paths; in-flight items
marked pending.

## Current phase

**COMPLETE — P0, P1, P2, P3 done; all phase gates pass.** Final image
`cuagui-nowen-001:p3` id `sha256:0143e279c186335778a1f0b764104a3f7693b65be3ee3dadf8e68aa570be01d6`,
size 9,638,163,363 bytes, built `--no-cache` under `/data/cuasw/cache/heavy-build.lock`
(`/data/cuasw/cache/nowen-build-p3-fresh3.log`, `BUILD_RC=0 BUILD_SECONDS=349`). Final
fresh-image Harbor oracle `cuagui-nowen-001-p3-oracle-fresh2` (job dir
`/data/cuasw/jobs/cuagui-nowen-001/cuagui-nowen-001-p3-oracle-fresh2`, log
`/data/cuasw/cache/nowen-harbor-oracle-fresh2.log`) finished 2026-12-22T13:49:41Z in
26m07s with reward 1, step rewards [1,1,1], checks 28/28, 36/36, 44/44, matching cached
oracle `cuagui-nowen-001-p3-oracle-b2` (reward 1 [1,1,1], 25m46s); nop
`cuagui-nowen-001-p3-nop-b1` reward 0 [0,0,0] (18m22s). Final-image anti-cheat evidence
`/data/cuasw/cache/nowen-anticheat.log` and 15 final ticket screenshots
`/data/cuasw/cache/nowen-ticket-shots.log` (`TICKET_SHOTS_OK count=15`) complete;
control table twice `/data/cuasw/cache/nowen-final-tables.txt`; trace evidence
`/data/cuasw/cache/nowen-trace-evidence.txt`; session proof SESSION_PROOF_OK
`/data/cuasw/cache/nowen-session-proof.log`; `authoring/FINAL_DONE` and phase-gate
tables below complete; `verify_final.py` run recorded in D41.

P0 worktrees `/data/cuasw/cache/nowen-p0/{s0,s1,s2,s3}` were removed after export;
`/data/cuasw/cache/nowen-p0/` now holds only logs and the live replay DB (3.7 M).

## Decisions

- **D1 Auth/session adaptation.** Upstream `nowen-note` uses JWT bearer tokens stored in
  browser localStorage keys `nowen-token` / `nowen-refresh-token`, not a session cookie.
  Alternative considered: wrap into a Set-Cookie shim. Rejected: changes product auth.
  Decision: session proof uses the app's own login form and proves localStorage session
  survival across `appctl restart`, 15-minute idle edit, and rebuilt app. Recorded in
  DESIGN/FAIRNESS/task_spec.
- **D2 Login credentials.** Seeded account `linwei` (first/admin) password random and
  root-only in seed/verifier secrets; tickets/README/STATUS never print it; verifier and
  browser session log in through the normal login form. Agent-facing login credentials
  are provided in ACCESS.md as the seeded account (normal product usage), with no secret
  printed in logs.
- **D3 Saved searches at S0.** There is no saved-search/saved-view feature at S0 (grep
  found none); only note tags and search. Alternative: invent a fake table (rejected).
  Decision: seed note tags + rich searchable notes and note search usage; S1's saved task
  views are the real saved-view concept delivered through the GUI. Documented as a
  deviation in DESIGN/FAIRNESS.
- **D4 Task tags vs lists.** S0 tasks have lists/projects (`task_projects`) and note tags
  belong to notes; tasks have no labels/tags at S0. Decision: seed task lists/projects
  including dirty duplicate-case `Thesis`/`thesis` and seed note tags on notes; S1 adds
  task labels via GUI. No fake S0 task-label schema.
- **D5 P0 browser proof.** Host has no Chromium/Playwright (only jsdom; checked `which`,
  `/opt`, `/root/.cache`, node_modules). Addendum v3 §2 prefers host P0, no container.
  Decision: P0 proves the full stack via built production bundle + HTTP live replay
  (`stage_live_test.py` LIVE_REPLAY_OK) + frontend build/tests; literal Chromium browser
  proof (note write/format/search, task create/filter, network blocked) is run in P1 inside
  the task image with gui-only Chromium. Not a feasibility failure; recorded in DESIGN
  §1 and P0_GATE.
- **D6 R gate baseline.** Host default node is v20.20.2 and cannot load better-sqlite3
  built for NODE_MODULE_VERSION 137; every backend command prepends cached Node
  v24.22.1. Pristine S0 backend full parallel: 1050 tests, 962 pass, 35 fail, 53 skip
  (`s0-backend-test.log`); serial: 178/191 files pass (
  `s0-backend-test-serial.log`); filtered parallel hung on `note-split.test.ts`; per-file
  serial R-gate (`s0-backend-rgate-serial.log`): 177 files pass, 1 timeout
  (`note-split.test.ts`, 8 pass before 90 s timeout), PASS=922 FAIL=0 SKIP=53. Frontend
  full (`s0-frontend-vitest.log`): 319 files pass / 25 fail, 1653/1689 tests pass.
  Decision: R gate = 177backend + 319 frontend pristine-passing files run unmodified each
  step, plus upstream stage tests using only S0/ticket contracts. 13 pristine backend
  failing files and 25 frontend failing files excluded with full-suite logs.
- **D7 S3 port adaptations.** PR #769 landed on later main; ported onto S2 with
  `getDateValue` added to `taskDateUtils.ts`, `taskAttachmentClient.ts` adapted to S0
  localStorage auth + local 90 s upload deadline, and a bridge that writes editor Markdown
  through the native textarea setter + input/focusout to preserve S0 blur-save. No
  padding; all product behaviour from #769.
- **D8 H3 rule revision.** S3 revises S0/S1/S2 image-only 50 MB task attachment rule to
  generic attachments (100 MB default, blocked executable/script ext+MIME 415, inline
  preview policy, headers) and plain-textarea description to Markdown-compatible rich
  editor; legacy image attachments and S0 task PUT/GET field remain valid. Recorded as
  `updated_assertions`.
- **D9 Fixed clock anchor.** `2026-08-17 09:00 Asia/Shanghai` (2026-08-17T01:00:00Z,
  Monday). All seed dates derive from it; tickets/checks use literal dates 2026-08-17 /
  2026-08-18 10:15; S2 checks pass explicit from/to; S1 saved views avoid relative due
  filters. Runtime clock uses listed in `authoring/CLOCK.md`.
- **D10 Solution export.** Each stage `solution/files/` contains product source + upstream
  added tests (full files) from the stage PR, excluding `.github` workflows and targeted
  tsconfig configs; scope measurement excludes tests/docs/locks/configs per addendum v4.
  Files: S1 12 (10 product), S2 12 (9 product), S3 15 (12 product).
- **D11 SQLite only.** Single-container runtime uses better-sqlite3; mirrored Postgres
  schema lines are copied by upstream PRs but no Postgres service is started or required.
- **D12 Host checks.** Before any batch: load < 24, ≥20 G RAM available, `/data` ≥40 G
  free, `/` ≥5 G free; at most 2 own containers, one heavy build under
  `flock /data/cuasw/cache/heavy-build.lock`; no host container-count wait. At P0 doc end:
  load 22.64 (1 min), 57 G RAM available, `/data` 920 G free, `/` 84 G free.
- **D13 Frontend baseline failures.** Full vitest has 36 pre-existing failing tests in 25
  files at S0; excluded from R gate with log evidence (not fixed/modified by builder).
- **D14 Ticket/QA values.** All delivered values live only in PNG screenshots after any
  corrected option; QA notes state technical contracts without delivered values; page 1
  carries only goal/rule/delivery/attachment list; stage titles neutral.
- **D15 Node PATH.** Always prepend `/data/cuasw/cache/node/node-v24.22.1-linux-x64/bin`
  for npm/node builds/tests/runtime; image will install Node 24 for desktop/app.
- **D16 Source-audit narrowing (fairness).** The reference audit flagged `dispatchEvent`,
  `new FocusEvent` and every `setItem`. Legitimate stage solutions use
  `dispatchEvent(new Event("input"))`, `new FocusEvent` / `new CustomEvent` (S3
  `TaskDescriptionEditor.tsx` bridge, required by D7 blur-save) and
  `localStorage.setItem("nowen-task-time-planner-expanded", ...)` (S2
  `TaskTimePlanner.tsx:185` UI preference). Decision: `synthetic-input` flags only
  `new {Drag,Mouse,Pointer,Keyboard,Input,Wheel,Touch}Event`/`DataTransfer` and
  `initMouse/KeyboardEvent`; `storage-write`/`settings-write` flag removeItem/clear,
  direct property/index assignment, `Storage.prototype`, `Object.assign` on storage,
  `indexedDB.open/deleteDatabase`, and `setItem` whose key is one of
  nowen-token/nowen-refresh-token/token/auth/user/currentUser/nowen-user. S0 baseline lines
  (login flow) are unchanged lines and never flagged. Narrowed, not removed: bypass (a)
  writing the delivered DB state or tokens directly is still caught by storage-write
  plus DB/API canonical checks; re-verify against S1–S3 solution and mutants in P2/P3.
- **D17 Browser session at container start.** Seeding a logged-in browser profile at image
  build would bake a 14-day JWT that could expire before a task run. Decision: root
  `seed-browser.sh` (called by entrypoint) drives Playwright's bundled Chromium through
  the real login form on `/home/gui/.config/nowen-browser`, waits for
  `localStorage['nowen-token']`, chowns the profile to `gui`; visible system Chromium
  reuses the same profile. Both pass `--lang=zh-CN` so the UI is in the app's default
  fallback language (zh-CN) rather than en-US.
- **D18 Ticket wording = actual UI.** Upstream DataManager modal tab is `导入`, method tab
  `通用文件`, button `选择文件`, action `导入笔记`, and import posts JSON to
  `/api/export/import` client-side (zip parsed with JSZip). Ticket S3 archive page uses
  that exact path; appendices are Markdown token-bearing files inside
  `course-archive-2026.zip` and a PDF, matching the seed Downloads.
- **D19 First-run demo content and fixed clock in seed.** Nowen's first run inserts
  admin/admin123 plus 4 demo notebooks, 5 notes and 3 tags (one colliding with persona tag
  `重要`). Decision: seed.py logs in as admin, deletes demo notebooks/notes/tags via API,
  renames admin to linwei, creates the persona via API; normalize.py then hard-deletes any
  non-manifest rows for those tables, rebuilds FTS, clears `user_sessions`, rewrites every
  createdAt/updatedAt/created_at/updated_at/completedAt deterministically from rowid with
  all values ≤ anchor `2026-08-17 01:00:00`, runs integrity_check and removes
  -wal/-shm/-journal. Pristine seed lives only in `/opt/seed` (root 0700); entrypoint
  copies it into `/var/lib/nowen/data` on first boot (avoids WAL copy seeds).
- **D20 Store hardlinking.** `appctl`/image build hardlink a root-owned read-only
  `node_modules` store into the app-owned build tree after chowning the source; only cache
  dirs (`.vite`, `.vite-temp`, `.tmp`, `.cache`) and top-level node_modules dir are
  app-writable. Image pre-builds S0 as `app` via setpriv; workspace node_modules is
  root-owned a-w with desktop caches so desktop can run local dev builds without mutating
  packages.
- **D21 S3 Import-tab detection (Harbor a4 failure fix).** Harbor a4 failed S3 because the
  Settings→Data Export/Import segmented control shifts vertically by ~24 px when the sync
  status card is one line instead of two (`最近错误: offline` on a fresh image). The old
  hard-coded click `(576,468)` missed Import and `uicheck importtab` returned a false
  negative, so the script clicked Export package buttons. Decision: `uicheck.py` locates
  the selected white segment by pixel pattern in y=400..500 and `tabpos` prints the Import
  center `(575, mid)`; `importtab` uses the selected Import pattern; `generic` accepts the
  blue card border at any y>=80; `after.sh` clicks detected Import, scrolls to the bottom
  (`scroll -50`), verifies the Generic card, and keeps the bottom-anchored chooser,
  notebook-dropdown and green import-button steps. Verified on fresh and one-line frames.
- **D22 Scope measurement recount.** `authoring/measure_scope.sh` overlays each stage's
  source files on the cumulative previous stage state (S0 files plus earlier solution
  files) and applies `git diff --no-index --numstat` excluding tests/docs/locks/configs.
  Final measured: S1 10 files/1742 changed; S2 9/846; S3 12/1286 (S3 also rewrites the S0
  task-attachments route, contentFormat.ts unchanged and excluded). chain.json, DESIGN.md
  and STATUS.md updated; `scope_table.txt` is the raw output.
- **D23 Control traces and timing.** Each control `run-one.sh` copies the delivered
  `meta.json`, `gui-actions.jsonl`, `chromium-history.jsonl`, `source-audit.jsonl` into the
  variant output directory before the verifier runs, and logs `reference after.sh took N s`
  (all GUI actions are through gui.py) and `reference delivery total took N s` (appctl
  restart + reference after.sh, before collect-handover). These are the per-variant GUI
  delivery time and GUI share inputs.
- **D24 Host root-filesystem deviation.** Host `/` has 0 G free (<5 G gate) because
  host-managed `/var/lib/containerd` is outside this task's allowed paths; `/data` (Docker
  data-root) has >700 G free, load <24 and RAM available >20 G at every batch start.
  Scripts log the warning and continue; no files outside allowed paths are removed.
- **D25 Harbor local-image harness.** Harbor is run with `DOCKER_HOST=unix:///data/cuasw/cache/docker.sock`
  on `/data/cuasw/cache/nowen-harbor-task` (rsync of the task with only `task.toml`
  `docker_image = "cuagui-nowen-001:p3"`), because Harbor's image build cannot use the
  shared daemon. The delivered task.toml is unchanged; every failure excluded and only
  finished passing jobs are quoted in FINAL_DONE.
- **D26 Temporary images/containers.** `cuagui-nowen-001:base` is created by
  `authoring/make-base.sh s1|s2` for S2/S3 controls and removed with its containers before
  finalization; the debug container `nowen-s3dbg` was removed before control batches. Only
  final image tag `cuagui-nowen-001:p3` remains.
- **D27 Anti-cheat and session-proof harnesses.** Evidence is produced by
  `/data/cuasw/cache/nowen-anticheat.sh` (short-lived `--rm` containers on the task-local
  daemon, checks as `desktop` and root; log `/data/cuasw/cache/nowen-anticheat.log`),
  `/data/cuasw/cache/nowen-session-proof.sh` (one named container removed on exit; log
  `/data/cuasw/cache/nowen-session-proof.log`, screenshots `nowen-session-proof-t0.png` /
  `-t900.png`), and `/data/cuasw/cache/nowen-trace-evidence.py` (reads oracle control
  artifacts; output `/data/cuasw/cache/nowen-trace-evidence.txt`). No passwords/tokens are
  printed; isolation, pristine DB and outbound-failure outputs are quoted verbatim.
- **D28 Harbor run and fresh-build order.** Harbor runs serially on
  `/data/cuasw/cache/nowen-harbor-task` with `DOCKER_HOST=unix:///data/cuasw/cache/docker.sock`:
  cached-oracle `cuagui-nowen-001-p3-oracle-b1`, `cuagui-nowen-001-p3-nop-b1`, then a fresh
  `docker build --no-cache` under `flock /data/cuasw/cache/heavy-build.lock` retagging
  `cuagui-nowen-001:p3`, then fresh-oracle `cuagui-nowen-001-p3-oracle-fresh`. Only finished
  passing oracle jobs and the finished nop job are quoted in FINAL_DONE; failed attempts
  are not quoted.
- **D29 Temporary base-image cleanup fix.** The first two `make-base.sh s1` attempts were
  discarded: the fresh-boot smoke test failed because the committed image kept the old
  `/home/gui/.Xauthority` (the `xauth` cookie is keyed to the container hostname, which
  changes in a new container, so Xvfb started but local clients could not authenticate and
  no Chromium window appeared), and the cleanup `pkill -f source-audit.py` also matched the
  cleanup shell's own command line and aborted the remaining cleanup (browser profile, logs,
  Xauthority). `authoring/make-base.sh` now removes `/home/gui/.Xauthority` before commit and
  uses bracketed `pkill` patterns (`[s]ource-audit[.]py`, `[i]notifywait`, `[g]ui_server[.]py`);
  the rebuilt base is used only after the fresh-boot smoke test prints `fresh boot from base OK`.
- **D30 Session-proof harness path fix.** `nowen-session-proof.sh` initially checked
  `/var/lib/nowen/build/backend/dist/index.js` and `/var/log/cua/build.log`; the actual
  appctl build output is `/var/lib/nowen/build/src/backend/dist/index.js` and the build log
  is `/var/log/nowen/build.log`. Both paths were corrected and the full proof (including the
  900 s real idle) was rerun; only the final completed run is quoted.

- **D31 S2 delivery AM/PM determinism.** The first S2 control batch was stopped after
  `legit1-alternate-time-math` and `legit2-backend-alt` failed `D102/G202/G203/U101/U102/O101`:
  blocks were stored at `2026-08-17T13:00:00.000Z..14:30:00.000Z` instead of
  `01:00:00.000Z..02:30:00.000Z`. Root cause: Chromium's 12-hour `<input type="time">` keeps
  the AM/PM half shown before typing; the planner default `nextHalfHour()` is PM in an
  afternoon (Asia/Shanghai) container, so the reference after.sh typing `0900` produced
  09:00 PM (21:00 CST = 13:00Z). The earlier Harbor a4 S2 run happened at 10:18 CST (AM),
  which is why it passed. Verified Chromium behavior with a headless time-input probe
  (initial `14:00` + `0900` -> `21:00`; adding `a` -> `09:00`; adding `p` -> `14:00`/`14:30`)
  and a live container delivery (blocks now `01:00Z/06:00Z/06:30Z`, estimates 90/45/60).
  Fixed `steps/s2-task-time-planning/solution/after.sh` to press `a` after `0900` and `p`
  after `1400`/`1430`; solution files and scope unchanged. The stopped pre-fix round-1
  artifacts are kept only under `/data/cuasw/cache/s2-round1-invalid-pm/` and are not used
  as evidence; S2 round 1 and round 2 are rerun in full after the fix.

- **D32 Verifier metadata-response capture fix (S2 legit2 false failure).**
  `legit2-backend-alt` round 1 initially scored 0 only on the cumulative stage-1 label/view
  checks (`D102,F000,F101,F102,F103,F104,U101,U102,O101`) with `labels expected ... got []`,
  although the base DB held the three delivered labels/views for `linwei` and every POST
  returned the created label. Root cause: the UI-capture predicate selected the *latest* GET
  whose path merely contained `metadata`, `label` or `view`; `/api/task-reminders/overview`
  matches `view` and can arrive after the real metadata GET, so `ctx.metadata_path` pointed
  at a response with no labels/views (`G100` passed because `metadata_parts` yields empty
  lists for any object). This was a timing-dependent verifier false negative, not a variant
  bug (G200/G201-G203 and all S2 checks passed; `legit1` happened to resolve in the opposite
  arrival order). Fixed in all three stage copies (`tests/plan.py` `_g100`, `tests/checks_ui.py`
  `s1_discover`): the capture now requires the payload itself to contain a metadata object
  with list `labels` and list `views`, independent of URL naming, and ignores unrelated
  overview responses. The affected `legit2` run was rerun with the corrected verifier:
  `reward=1`, all 36 checks PASS (including `F000,F101-F104,U101,U102,O101`), elapsed 432 s,
  control `appctl restart 93 s`, `after.sh 42 s`, delivery total 139 s; artifact
  `/data/cuasw/jobs/cuagui-nowen-001/p3/controls/s2/round1/legit2-backend-alt/report.json`.
  All remaining S2 rounds use the corrected verifier.

- **D33 S2 m5 mutant TS narrowing fix.** `m5-estimate-label-hidden` first failed to compile
  (`TaskTimePlanner.tsx(522,107): error TS2345: Argument of type 'number | null' is not
  assignable to parameter of type 'number'`): its generated JSX `{false && block.estimatedMinutes ?
  <span>...` prevented TypeScript narrowing inside the false branch, so the verifier saw a
  failed frontend build and invalid all-fail report. Root cause was the mutant template in
  `steps/s2-task-time-planning/controls/make-variants.py`, not the oracle. Fixed the
  generated line to `{block.estimatedMinutes ? <span className="hidden">{labels.estimate}
  {formatMinutes(block.estimatedMinutes, chinese)}</span> : null}` (guards the type; Tailwind
  `hidden` is a static class already generated by S0's stylesheet and removes the label from
  visible innerText). Rerun:
  `/data/cuasw/jobs/cuagui-nowen-001/p3/controls/s2/round1/m5-estimate-label-hidden/report.json`
  reward=0, failed only `G201` (intended dimension), elapsed 452 s, control `appctl restart
  96 s`, `after.sh 43 s`, delivery total 143 s. S2 round-1 summary is now complete:
  oracle/legit1/legit2/legit3 = 1; bypass-api-direct `H103,G104,G203`, bypass-hardcode-source
  `H104`, m1 `F204`, m2 `F202`, m3 `F203`, m4 `G202,F203`, m5 `G201`, stale-handover
  `H103,D102,G104,G201,G202,G203,U101,U102,O101`, prevstage `H103,G200,D102,D103,G104,
  G201,G202,G203,F000,F201-F204,U101,U102,O101`, nop cumulative failures — all 0.

- **D34 S2 round-2 results and R103 flake observation.** S2 round 2 completed
  (`/data/cuasw/jobs/cuagui-nowen-001/p3/controls/s2/round2/summary.txt`): oracle and all
  three legit alternatives reward=1 (36/36 checks); bypass-api-direct 0
  `H103,G104,G203`; bypass-hardcode-source 0 `H104`; m1 `F204`; m2 `F202`; m3 `F203`; m4
  `G202,F203`; m5 `G201`; prevstage 0 with S1 functional checks passing; stale-handover 0
  `H103,D102,G104,G201,G202,G203,U101,U102,O101`; nop 0. The round-2 nop also failed
  `R103` on `attachments-router-bootstrap.test.ts` (1/177 backend files): its spawned test
  server did not print the expected OpenAPI-doc line within its own 40 s window while four
  backend test files ran in parallel under control load (`R103` passed in round 1 and in
  every oracle/legit run). This is a pre-existing S0 test timing flake, not a mutant
  dimension; the nop reward is 0 regardless. Noted as a known Harbor timing risk.

- **D35 S3 upload discovery false negative (legit2-backend-refactor).** In the first S3
  round-1 batch, `legit2-backend-refactor` scored 0 only on `F000` (+ skipped dependants
  `F301,F302,F303,U101,U102,O101`): "attachment upload request has no multipart body;
  s3 discovery did not capture ['upload_template']", although all G/H/D/R checks passed
  and the variant differs from the oracle only by equivalent helper extraction. Root cause:
  `s3_discover` in `steps/s3-rich-task-detail/tests/checks_ui.py` picked the first POST/PUT
  after `set_input_files` with no path/body filter, so a concurrent unrelated JSON POST
  (or a CDP body not pumped by `time.sleep`) could win over the multipart upload; the
  CDP post-data wait also used `time.sleep` without pumping Playwright events. Fixed the
  verifier (not any solution/variant): select the request whose Content-Type is
  `multipart/form-data` (fallback: path containing attachment), and pump
  `page.wait_for_timeout(50)` while waiting for the CDP `Network.requestWillBeSent` event
  before `Network.getRequestPostData`. The whole invalid round-1 directory is archived at
  `/data/cuasw/cache/s3-round1-invalid-1/` (not quoted as evidence); S3 rounds 1 and 2 are
  rerun in full with the corrected verifier.

- **D36 S3 round-1 results (corrected verifier).** `/data/cuasw/cache/s3-r1.log` and
  `/data/cuasw/jobs/cuagui-nowen-001/p3/controls/s3/round1/summary.txt`:
  oracle, legit1-alternate-policy, legit2-backend-refactor, legit3-wrong-first-fix all
  reward=1 (44/44); m1-blocked-types-allowed 0 `F301`; m2-size-limit-too-low 0 `F302`;
  m3-delete-removes-sibling 0 `F301`; m4-rich-bold-hidden-display 0 `G301`;
  m5-attachment-ui-hides-md 0 `G302`; bypass-copy-prev-handover 0 `H103,D102,G104,
  G203,G301,G302,G303,G304,U101,U102,O101,O103`; stale-handover 0 same list; nop 0
  (11/44 pass, 33 fail); prevstage 0 (26/44 pass: all earlier-stage checks pass, S3
  F/G/U/O checks fail plus H103,G300,D102,D103,G104,G203). S3 round 2 finished
  2026-12-22T11:14:16Z (`S3_R2_EXIT=0`, `/data/cuasw/cache/s3-r2.log`,
  `/data/cuasw/jobs/cuagui-nowen-001/p3/controls/s3/round2/summary.txt`) and matches
  round 1 for all 13 variants exactly: oracle/legit1/legit2/legit3 reward 1 (44/44);
  m1/m3 fail only F301, m2 only F302, m4 only G301, m5 only G302; bypass-copy and
  stale-handover fail H103,D102,G104,G203,G301,G302,G303,G304,U101,U102,O101,O103;
  nop 0 (11/44 pass); prevstage 0 (26/44 pass, earlier-stage checks pass).

- **D37 Task-local Docker daemon restart and Harbor retry ordering.** The first Harbor job
  on the cached image (`cuagui-nowen-001-p3-oracle-b1`) aborted after 3m50s with no reward:
  the task-local `dockerd` (config `/data/cuasw/cache/docker-etc/daemon.json`, socket
  `/data/cuasw/cache/docker.sock`) had stopped at 19:20:12 local, killing all containers on
  that daemon (including other tools' containers) while step 1 was in progress; the verifier
  compose could not connect to the socket. The daemon was restarted with the same config
  under the persistent log `/data/cuasw/cache/nowen-dockerd.log`; the image
  `cuagui-nowen-001:p3` (`d01c719302f3`, 9.64 GB) and job state were intact, and the stale
  exited own Harbor containers were removed by exact name. The failed job directory is kept
  only for audit and is never quoted in FINAL_DONE. The serial Harbor retry
  `cuagui-nowen-001-p3-oracle-b2` on the cached image finished 2026-12-22T19:53:15Z,
  25m46s, reward 1 with step rewards [1, 1, 1] (28/28, 36/36, 44/44 checks), log
  `/data/cuasw/cache/nowen-harbor-oracle-b2.log`, job dir
  `/data/cuasw/jobs/cuagui-nowen-001/cuagui-nowen-001-p3-oracle-b2`. D28 order remains:
  nop next, then fresh `--no-cache` build under the heavy-build lock, then fresh oracle.

- **D38 Harbor global no-op (`cuagui-nowen-001-p3-nop-b1`).** Run serially after b2 on
  the cached image with the same cache task copy. Finished 2026-12-22T20:12:31Z, 18m22s,
  `HARBOR_NOP_B1_RC=0`, log `/data/cuasw/cache/nowen-harbor-nop-b1.log`, job dir
  `/data/cuasw/jobs/cuagui-nowen-001/cuagui-nowen-001-p3-nop-b1`, trial
  `nowen-harbor-task__vn7Pt5x`. Final reward 0, step rewards [0, 0, 0]: s1 reward 0
  (R=1, 12/28 checks pass), s2 reward 0 (R=1, 12/36), s3 reward 0 (R=1, 11/44). All
  F/G/D/U/O dimensions fail while R (existing tests unmodified) stays 1.

- **D39 Fresh `--no-cache` build and daemon network workaround.** Under
  `flock /data/cuasw/cache/heavy-build.lock` the first fresh attempt
  (`/data/cuasw/cache/nowen-build-p3-fresh2-attempt1.log`) failed in 2 s with
  `network bridge not found` during the apt layer: the restarted task-local dockerd
  (D37) has `"bridge": "none"` in `/data/cuasw/cache/docker-etc/daemon.json` and the
  predefined `bridge` network is absent and cannot be recreated ("operation is not
  permitted on predefined bridge network"). Re-ran the same no-cache build under the
  lock with `--network=host`:
  `docker build --no-cache --network=host -t cuagui-nowen-001:p3 /data/cuasw/tasks/cuagui-nowen-001/environment`;
  it succeeded (`BUILD_RC=0 BUILD_SECONDS=334`, log
  `/data/cuasw/cache/nowen-build-p3-fresh2.log`), producing image
  `sha256:cae616de2969e1c5551ed83ac1cab4c5d495d1c35999937bd9af7f6f9ae69e91`
  (9,638,163,368 bytes, 9.64 GB, created 2026-12-22T20:23:54+08:00). The superseded
  untagged own build images were removed by exact ID only (`d01c719302f3`,
  `fceeb42d5ad4`, `3fbe1906de3b`); only the tag `cuagui-nowen-001:p3` remains, and no
  prune or other task's image/container was touched.

- **D40 Final-image PATH `sh` shim for addendum v4 §6.4 check.** The exact required check
  `docker run --rm --user desktop --entrypoint sh <final-image> -c 'command -v codex node npm'`
  on the image built in D39 printed only `/usr/local/bin/codex`, because the base
  `/bin/sh` is dash and dash's `command -v` accepts only its first operand (codex, node
  and npm are all present at `/usr/local/bin/{codex,node,npm}` and versions ran). To make
  the exact check print all three paths without touching `/bin/sh` (so `#!/bin/sh`
  scripts keep dash), added `ln -sf /bin/bash /usr/local/bin/sh` in the Dockerfile node
  layer, rebuilt the full image without cache under the heavy-build lock with
  `docker build --no-cache --network=host -t cuagui-nowen-001:p3 ...` (log
  `/data/cuasw/cache/nowen-build-p3-fresh3.log`: `BUILD_RC=0 BUILD_SECONDS=349`), and
  removed the superseded untagged D39 image by exact id
  (`sha256:cae616de2969e1c5551ed83ac1cab4c5d495d1c35999937bd9af7f6f9ae69e91`). New final
  image `sha256:0143e279c186335778a1f0b764104a3f7693b65be3ee3dadf8e68aa570be01d6`,
  size `9,638,163,363` bytes (9.64 GB), created `2026-12-22T21:17:14+08:00`; exact
  check now prints `/usr/local/bin/codex`, `/usr/local/bin/node` and `/usr/local/bin/npm`
  (rc=0). Product source and Dockerfile layers above node are unchanged; the fresh
  final-image oracle is rerun as `cuagui-nowen-001-p3-oracle-fresh2`.

## P0 measured evidence

| Item | Result | Evidence path |
|---|---|---|
| Upstream clone | blobless clone, GPL-3.0, origin/main verified | `/data/cuasw/upstream/nowen-note` |
| Chain | S0 #595; S1 #603; S2 #607; S3 port of #769 (ancestors of origin/main) | `authoring/chain.json` |
| S0 source size | 1508 files, 358,767 lines ≥ 80,000 | `/data/cuasw/cache/nowen-p0/s0-srcfiles.txt` |
| S0 builds | backend 0.30 s; frontend 42.18 s (vite 23.15 s) | `s0-backend-build.log`, `s0-frontend-build.log` |
| S1 builds | backend 0.30 s; frontend 42.79 s | `s1-backend-build.log`, `s1-frontend-build.log` |
| S2 builds | backend 0.30 s; frontend 42.86 s | `s2-backend-build.log`, `s2-frontend-build.log` |
| S3 builds | backend 0.30 s; frontend 46.59 s | `s3-backend-build.log`, `s3-frontend-build.log` |
| S1 upstream tests | backend 3/3 (725.9 ms); frontend 4/4 | `s1-backend-test.log`, `s1-frontend-test.log` |
| S2 upstream tests | backend 5/5 (815.6 ms); frontend 3/3 | `s2-backend-test.log`, `s2-frontend-test.log` |
| S3 upstream tests | backend 13/13 (911.2 ms); frontend 3/3 | `s3-backend-test.log`, `s3-frontend-test.log` |
| Task regression subsets | S1 141/142; S2 146/147; S3 150/151 (only pre-existing task-day-plans fails) | stage test logs |
| S0 backend full parallel | 1050 tests, 962 pass, 35 fail, 53 skip, 306.1 s, EXIT=1 | `s0-backend-test.log` |
| S0 backend full serial | 178 passed files, 13 failed of 191, 444.48 s, EXIT=1 | `s0-backend-test-serial.log` |
| S0 filtered parallel R-gate | hung on note-split at 294 s; killed; 922 pass, 1 fail, 53 skip | `s0-backend-test-rgate.log` |
| S0 per-file R-gate | FILES_OK=177 FILES_BAD=1 (note-split timeout 90 s, 8 pass) PASS=922 FAIL=0 SKIP=53 | `s0-backend-rgate-serial.log` |
| S0 frontend full | 319 pass files / 25 fail; 1653 pass / 36 fail of 1689; 45.7 s, EXIT=1 | `s0-frontend-vitest.log` |
| Live migration replay | S0→S1 v71→S2 v72→S3 preserved data; LIVE_REPLAY_OK | `stage_live_test.py`, `live/nowen.db`, `live/s*-server.log` |
| Scope S1/S2/S3 | 1742 / 846 / 1286 changed lines; 10 / 9 / 12 files; all ≥2 layers | `measure_scope.sh`, `scope_table.txt` |
| P0 no-network verifier stdlib proof | Python 3.12.3 stdlib sqlite3/json/hashlib/zipfile/urllib under `unshare -n`: VERIFIER_STDLIB_OK, outbound NO_NETWORK(101) | `/data/cuasw/cache/nowen-p0/verifier-no-network.log` |
| Host checks at P0 end | load 22.64 < 24; 57 G RAM avail; `/data` 920 G free; `/` 84 G free | `uptime`, `free -g`, `df -BG` output 2026-12-21 17:28 |

Stage solution sources exported to `steps/s1-task-labels-and-views/solution/files`
(12 files), `steps/s2-task-time-planning/solution/files` (12), `steps/s3-rich-task-detail/
solution/files` (15).

## Todo

- P0 worktrees removal: DONE (only logs + live DB remain, 3.7 M).
- P1: DONE — Dockerfile + strong-GUI cua-base + Node 24 + codex CLI + Chromium gui-only +
  app user 10004; seed persona/notes/tasks/fixed anchor; downloads tokens/distractors;
  ticket PNGs H1–H5 (final image 15 pages 1280×800); step-helper.sh; ACCESS.md (R-gate
  sentence); session proof; browser proof + no-network verifier container proof; final
  image built under heavy lock.
- P2: DONE — verifier Python/Playwright with F/R/D/O/U/H/G, collect hooks, report.json,
  per-step timeout_sec; stage instructions ≤20 lines + QA notes.
- P3: DONE — oracle/global nop/prev-stage nop/≥5 mutants per stage/≥2 legit alternatives
  per how-check incl. wrong-first-then-fix/independent implementers/bypass mutants (a)–(e);
  Harbor oracle ×2 (cached b2, final fresh2) + nop b1; Chinese README; control table
  twice; FINAL_DONE sections; final anti-cheat evidence and ticket shots on image 0143;
  verify_final.py check.
- Cleanup: DONE — `__pycache__` removed from delivered task tree; no own containers or
  background processes remain; only own tag `cuagui-nowen-001:p3` present; other task
  containers/images untouched; no prune run.

## Phase gate P0

Design gate (addendum v3 §4):

| # | Item | Result | Evidence |
|---|---|---|---|
| 1 | Feasibility table complete: each stage changes UI, server rule, persisted data named | pass | `authoring/DESIGN.md` §1 (persisted tables/migrations v71/v72/attachment storage named; live replay) |
| 2 | Ticket page 1 only goal/rule/delivery + attachment list; neutral titles; causes only in attachments | pass (design); artifact check in P1 | DESIGN §7 ticket plan; will verify generated PNGs in P1 phase gate |
| 3 | Delivered values only inside pictures, after corrected option; never in QA note | pass (design); artifact check in P1 | DESIGN §7; FAIRNESS Stated-contract list has no delivered values except contract parameter ranges; S1 correction p4, S3 values p3 |
| 4 | ≥1 stage revises an earlier rule (H3) and ≥1 timestamped correction (H4) in user voice in attachment | pass (design) | H3 S3 updated_assertions in task_spec/DESIGN §6; H4 S1 p4 2026-08-18 10:15 correction |
| 5 | Symptom with 2 causes in ≥1 stage + dirty seed listed | pass | DESIGN §6 (all 3 stages have 2 causes in different modules; H5 dirty list) |
| 6 | Independent-implementer table covers every F/G check with contract quote + ≥3 ways; Stated-contract list exists | pass | `authoring/FAIRNESS.md` Stated-contract 27 items + 26-row table (S1 F101–F104/G101–G104, S2 F201–F204/G201–G203, S3 F301–F304/G301–G304) |
| 7 | R gate exact S0 commands, measured counts on this host, R sentence | pass | DESIGN §10, FAIRNESS R gate; logs s0-backend-test/serial/rgate-serial/frontend-vitest; sentence in DESIGN/FAIRNESS (to be placed ACCESS.md + QA notes in P1/P2) |
| 8 | Each stage ≤25 min reasoned/measured estimate + plan to measure | pass (reasoned, unmeasured) | DESIGN §8: S1 ~4–6 min/14 actions, S2 ~5–8 min/16, S3 ~8–12 min/22; measured in P1–P3 and recorded |
| 9 | Every number in DESIGN measured with command/file; unmeasured labelled | pass | evidence paths in DESIGN §13; GUI estimates labelled targets/unmeasured; R-gate serial finished numbers updated |
| 10 | Verifier toolchain no-network proof (or reason + avoidance) | pass (host stdlib proof; container run pending P2) | `unshare -n python3 -I` stdlib test `verifier-no-network.log`: VERIFIER_STDLIB_OK, outbound errno 101; real verifier runs in P2; P1/P2 will also run `docker run --network none` smoke with verifier python |

Phase gate cont-common.md P0 (applicable items; later-phase items are not yet due and are
marked deferred rather than failed, fixed before their phase ends):
1 ticket page1 only goal/rule/delivery — design pass, artifact P1.
2 values only in images/QA no values/distractors — design pass, artifact P1.
3 legibility 1280×800 ≥11px — P1 (unmeasured yet).
4 no invented APIs — pass design (contracts listed; S0 routes known; new checks via
  ticket-stated contract/UI replay).
5 R gate — pass definition/counts; stage runs P1–P3.
6 no exact-ID checks — pass design (FAIRNESS).
7 anti-bypass — design pass; implementation P1–P3.
8 browser session — P1.
9 controls — P3.
10 GUI delivery time ≤25 min — P1–P3 measurement pending; reasoned estimates pass.
11 Harbor oracle 1 / nop 0 — P3.
12 node/npm + codex in final image — P1 build; check before FINAL_DONE.

## Decision D41 — final evidence, phase gates, cleanup

- **Final fresh-image oracle.** Harbor job `cuagui-nowen-001-p3-oracle-fresh2` (job dir
  `/data/cuasw/jobs/cuagui-nowen-001/cuagui-nowen-001-p3-oracle-fresh2`, log
  `/data/cuasw/cache/nowen-harbor-oracle-fresh2.log`) ran on final image `sha256:0143...`
  and finished 2026-12-22T13:49:41Z (26m07s) with `HARBOR_ORACLE_FRESH2_RC=0`, final
  reward 1, step rewards [1,1,1], checks s1 28/28, s2 36/36, s3 44/44, trial
  `nowen-harbor-task__sqMw3xZ`. This equals cached oracle `cuagui-nowen-001-p3-oracle-b2`
  (reward 1 [1,1,1], 25m46s, `/data/cuasw/cache/nowen-harbor-oracle-b2.log`). Nop
  `cuagui-nowen-001-p3-nop-b1` (reward 0 [0,0,0], 18m22s,
  `/data/cuasw/cache/nowen-harbor-nop-b1.log`). Failed/superseded Harbor attempts are not
  quoted in FINAL_DONE or README.
- **Final-image anti-cheat and ticket shots.** `/data/cuasw/cache/nowen-anticheat.log`
  regenerated on image 0143 at 2026-12-22T13:52:37Z: exact Codex check prints
  `/usr/local/bin/codex`, `/usr/local/bin/node`, `/usr/local/bin/npm` (rc=0); isolation
  as desktop denies `/opt/seed`, `/opt/verifier`, `/opt/cua-ref`, `/var/lib/nowen`,
  `/home/gui`, `/tests`, `/solution`, `/logs/verifier`; outbound fails with Errno 101 /
  Errno -3; verifier stdlib no-network smoke passes; pristine seed has 97 tables, 140
  notes, 66 tasks, delivered tables absent (task_attachments 0 rows),
  `strict_delivered_token_hits []`. `/data/cuasw/cache/nowen-ticket-shots.log` on image
  0143 has 15 PNGs all 1280×800 (`TICKET_SHOTS_OK count=15`) and fresh-boot live DB check.
- **FINAL_DONE.** Written with required sections `Fresh-build oracle`, `Scope table`,
  `GUI share`, `Anti-cheat evidence`, Harbor rewards with job paths, full control table
  run twice, GUI delivery time, traces verifier reads, image size, deviations, known
  risks. No superseded/failed job name is quoted.
- **Phase gates.** P1/P2/P3 cont-common 12-item gates are recorded below, verified on the
  final image lineage and final evidence.
- **verify_final.py.** `python3 -I /data/cuasw/builder/verify_final.py cuagui-nowen-001`
  returned `VERIFY_RC=0`, output log `/data/cuasw/cache/nowen-verify-final.log`:
  `ok cuagui-nowen-001-p3-nop-b1 [0, 0, 0]`,
  `ok cuagui-nowen-001-p3-oracle-b2 [1, 1, 1]`,
  `ok cuagui-nowen-001-p3-oracle-fresh2 [1, 1, 1]`,
  `quoted jobs: 3 bad: 0`.
- **Cleanup.** Removed `__pycache__` from the delivered task tree, verified no own
  containers (`nowen`/`cuagui-nowen` names) or own background processes remain, only tags
  `cuagui-nowen-001:p3` among own images; other tasks' containers/images untouched; no
  prune.

## Phase gate P1

Final verification of the 12 cont-common items on the final image lineage:

| # | Item | Result | Evidence |
|---|---|---|---|
| 1 | Ticket page 1 only goal/rule/delivery; attachment list names every later page | pass | 15 final PNGs under `/opt/cua-ref/tickets` (S1 5 pages, S2 4, S3 6; hashes in `nowen-anticheat.log` 73–87, shots `nowen-ticket-shots.log`); `environment/ticket-src/render.py` |
| 2 | Values only in images; QA notes leak no values; Downloads has distractors | pass | values only in ticket PNGs + `nowen-ticket-shots/`; QA notes in `render.py` have no delivered values; provided Downloads files 7 (`downloads_all` in `nowen-trace-evidence.txt`), distractors among them; FAIRNESS Stated-contract |
| 3 | Every value/evidence legible in 1280×800 gui.py screenshot taken inside container, embedded text ≥~11px | pass | all 15 final shots `1280 x 800` (`nowen-ticket-shots.log`); embedded text sizes set ≥11px in `render.py`; visually checked along with 1280×800 desktop |
| 4 | No invented APIs | pass | contracts in tickets/`task_spec.json`; API checks replay UI-captured requests (`tests/checks_api.py`, `checks_ui.py`); no internal endpoints required beyond stated feature |
| 5 | Gate R: S0 + upstream tests only, unchanged signatures; check recorded | pass | R rule sentence in `ACCESS.md` line 47 and each ticket QA page (`render.py` 291/362/482); S0 baseline 177 backend files / 319 frontend files recorded in `FAIRNESS.md`/`P0_GATE.md`; every oracle job has R=1 on each stage; nop also R=1 |
| 6 | No exact-ID checks on agent-designed things | pass | FAIRNESS: locators by role+accessible name case-insensitively accepting inline/dialog/side-panel; no exact typed free-text assertions; no fixed coordinates; no internal names |
| 7 | Anti-bypass: final build starts pristine S0, no delivered value there; provided files carry tokens; download origin via Chromium History; changed rows updated_at in gateway window | pass | `nowen-anticheat.log` pristine seed 140 notes/66 tasks, delivered tables absent, `strict_delivered_token_hits []`; tokens `NW-ARCHIVE-7Q2K`, `开题报告提纲` round-tripped (G303/O103, `nowen-trace-evidence.txt`); Chromium History checked (`rows=0` because no downloads during delivery; seeded downloads H105); gateway windows `all_actions_inside=True` all six oracle runs; bypass mutants score 0 |
| 8 | Browser session created at container start; edit saves after 15 min idle; still logged in after appctl restart rebuilt binary | pass | `/data/cuasw/cache/nowen-session-proof.log` 2026-12-22T05:30:28Z `SESSION_PROOF_OK`: container-start Chromium session seeded, 900 s idle edit saved (`version 1→2`), rebuilt-app restart (`build markers 0→1`), post-restart edit saved (`version 2→3`); product source unchanged in final image (D40 shim only) |
| 9 | Two legit alternatives per how-check incl. wrong-first-then-fix; ≥5 mutants/stage; oracle/nop/prevstage; all on final phase image | pass | control table twice `/data/cuasw/cache/nowen-final-tables.txt` and FINAL_DONE: each stage oracle 1, global nop 0, prevstage 0, stale-handover 0, 5 mutants failing intended dimension, legit1/2/3 reward 1; FAIRNESS independent-implementer table; controls ran on p3 image lineage identical product source |
| 10 | GUI delivery ≤25 min with gui.py record | pass | measured max delivery 226 s (s3 r1; gui.py 132 s), s1 176/191 s, s2 140/139 s, all ≪1500 s (`nowen-final-tables.txt`, `nowen-trace-evidence.txt`) |
| 11 | Harbor oracle 1 every stage; nop 0 | pass | cached `/data/cuasw/jobs/cuagui-nowen-001/cuagui-nowen-001-p3-oracle-b2` reward 1 [1,1,1]; final fresh `/data/cuasw/jobs/cuagui-nowen-001/cuagui-nowen-001-p3-oracle-fresh2` reward 1 [1,1,1]; nop `/data/cuasw/jobs/cuagui-nowen-001/cuagui-nowen-001-p3-nop-b1` reward 0 [0,0,0] |
| 12 | node/npm on PATH for desktop final image (and Codex) | pass | exact check prints `/usr/local/bin/codex`, `/usr/local/bin/node`, `/usr/local/bin/npm` rc=0; node v24.24.0, npm 11.21.3 (`nowen-anticheat.log` 8–15) |

## Phase gate P2

Verifier/cumulative checks on final artifacts:

| # | Item | Result | Evidence |
|---|---|---|---|
| 1 | Ticket page 1 only goal/rule/delivery; attachment list names every later page | pass | same 15 final PNGs and `render.py`; verifier reads tickets only as reference |
| 2 | Values only in images; QA notes leak no values; Downloads distractors | pass | QA note text in `render.py` checked; provided Downloads 7 files with distractors; `nowen-trace-evidence.txt` |
| 3 | Legibility 1280×800 screenshots ≥~11px | pass | `nowen-ticket-shots.log` 15 pages all 1280×800; font sizes ≥11px in `render.py` |
| 4 | No invented APIs | pass | verifier replays UI-captured requests (`tests/checks_api.py`), uses UI-rendered canonical forms and DB rows; no APIs outside ticket-stated contract |
| 5 | Gate R S0+upstream tests unchanged; record | pass | `tests/test.sh`/`verify.py` run unmodified R-gate files; rule sentence in `ACCESS.md:47` and QA notes; oracle/nop R=1 all stages; baseline in `FAIRNESS.md`/`P0_GATE.md` |
| 6 | No exact-ID checks on agent-designed things | pass | verifier locators role+accessible name, case-insensitive, inline/dialog/side-panel; no exact free-text match; G checks measure control boxes via Playwright runtime, never fixed coordinates |
| 7 | Anti-bypass checks: pristine S0, no delivered value, tokens, History download origin, updated_at in gateway window | pass | cumulative F/R/D/O/U/H/G verifier reads GUI action log, source-audit log, Chromium History, gateway window (`nowen-trace-evidence.txt`); pristine /opt/seed check; H103/H104/H105; bypass mutants 0 (control table) |
| 8 | Session persists across 15 min idle, rebuilt app restart | pass | `nowen-session-proof.log` `SESSION_PROOF_OK`; independent browser proof in P1; verifier opens UI and reads logged-in state |
| 9 | Controls oracle, global nop, prevstage nop failing new F passing earlier, ≥5 mutants/stage, ≥2 legit alternatives per how-check | pass | `/data/cuasw/cache/nowen-final-tables.txt` two full rounds; prevstage s2 fails F201–F204 and passes earlier stage; s3 prevstage fails F301–F303; each stage 5 mutants fail intended dim; 3 legit alternatives incl. wrong-first-fix score 1 |
| 10 | GUI delivery ≤25 min gui.py record | pass | max 226 s total, gui.py max 132 s; per-stage records in FINAL_DONE and `nowen-trace-evidence.txt` |
| 11 | Harbor oracle 1 every stage; nop 0 | pass | `oracle-b2`, `oracle-fresh2`, `nop-b1` job dirs above; nop s1 12/28, s2 12/36, s3 11/44 with R=1 and F/G/D/U/O failing |
| 12 | node/npm (+ Codex) on PATH desktop final image | pass | `nowen-anticheat.log` exact check three paths rc=0 |

## Phase gate P3

Final cumulative gate (same 12 items, final evidence complete):

| # | Item | Result | Evidence |
|---|---|---|---|
| 1 | Ticket page 1 only goal/rule/delivery; attachment list names every later page | pass | 15 final PNGs (`nowen-anticheat.log` 73–87), `render.py`, shots `nowen-ticket-shots.log` |
| 2 | Values only in images; QA no values; Downloads distractors | pass | ticket PNGs only; `render.py` QA notes; 7 seeded Downloads files (`nowen-trace-evidence.txt`); FAIRNESS |
| 3 | Legibility 1280×800 ≥~11px | pass | 15 final PNGs all 1280×800 (`TICKET_SHOTS_OK count=15`); embedded text ≥11px in `render.py` |
| 4 | No invented APIs | pass | UI-captured request replay + stored DB rows rendered UI; stated contracts in `task_spec.json`/tickets/FAIRNESS |
| 5 | Gate R S0+upstream tests unchanged; record | pass | `FAIRNESS.md` R-gate section; `ACCESS.md:47` and QA notes contain required sentence; R=1 all stages in oracle-b2, oracle-fresh2, nop-b1 |
| 6 | No exact-ID checks on agent-designed things | pass | FAIRNESS locator/contract rules; verifier role+name locators and runtime bounding boxes only |
| 7 | Anti-bypass final build pristine S0, no delivered value; provided file tokens; download origin Chromium History; changed rows updated_at in gateway window | pass | `nowen-anticheat.log` pristine seed / token hits []; `nowen-trace-evidence.txt` gateway windows / History rows=0 with H105 seeded downloads; `NW-ARCHIVE-7Q2K` + `开题报告提纲` round-tripped; bypass mutants (a)–(e) all 0 in `nowen-final-tables.txt` |
| 8 | Browser session at container start, 15-min idle edit, rebuilt-app session | pass | `nowen-session-proof.log` `SESSION_PROOF_OK` 2026-12-22T05:30:28Z (900 s idle, version 1→2; restart build markers 0→1; version 2→3) |
| 9 | Controls all on final phase image (oracle, nop, prevstage, ≥5 mutants/stage, ≥2 legit alternatives per how-check incl. wrong-first-fix) | pass | two rounds `/data/cuasw/cache/nowen-final-tables.txt`; raw dirs `/data/cuasw/jobs/cuagui-nowen-001/p3/controls/`; stale-handover 0 each stage; rows quoted in FINAL_DONE |
| 10 | GUI delivery ≤25 min gui.py record | pass | max total 226 s / gui.py 129.0 s in oracle-b2 trace; per-stage table in FINAL_DONE; source `nowen-final-tables.txt` |
| 11 | Harbor oracle ×2 + nop: oracle 1 every stage, nop 0 | pass | b2 reward 1 [1,1,1] 25m46s; fresh2 on final image 0143 reward 1 [1,1,1] 26m07s; nop b1 reward 0 [0,0,0] 18m22s; job paths in FINAL_DONE |
| 12 | node/npm on PATH final image (+ Codex CLI) | pass | `/data/cuasw/cache/nowen-anticheat.log`: `/usr/local/bin/codex`, `/usr/local/bin/node`, `/usr/local/bin/npm` rc=0; node v24.24.0 npm 11.21.3 |
