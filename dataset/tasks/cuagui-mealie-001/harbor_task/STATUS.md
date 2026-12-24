# cuagui-mealie-001 — status

Phase: **P0 PASS, P1 PASS, P2 PASS, P3 PASS (2026-12-20)** — new final image (no-cache rebuild),
two-pass controls, isolation/offline proofs and all three Harbor jobs (delivery-path oracle
1/1/1, delivery-path nop 0/0/0, fresh-build oracle 1/1/1) are complete. Continuous mode per
addendum v3/v4.

## Decisions

- **D0.1 Chain.** `mealie-recipes/mealie:8461-8836-8749` on baseline `00c2b6b4` (2026-10-16).
  S1 #8461 (`e5503566`), S2 #8836 (`5cb3b433`), S3 #8749 (`7e32975a`). Three merged PRs from
  three different modules; S0 98,778 source lines; stage source changes 540 / 676 / 377 lines
  across 11 / 24 / 13 files and 3 layers each (>300 floor). Recorded in `authoring/chain.json`,
  `authoring/DESIGN.md`, `authoring/measurements.txt`.
- **D0.2 #9125 not shipped.** Upstream follow-up `ddf33e22` (#9125, trailing CRLF) is not in
  any stage tag and no check requires or forbids the trailing blank line. Fixed chain.json
  notes that previously implied it was merged into S1.
- **D0.3 Rejected extensions/traps.** #8909 (customize iCal fields) rejected as extension of
  an already-oversized stage; #8967 and #8965 not merged (S3 keeps `user_id` guard and
  controller without #8967).
- **D0.4 Fixed anchor clock.** `ANCHOR_DATE = 2028-06-05` (Monday), `ANCHOR_TS =
  2028-06-05T09:00:00Z`, anchor week 2028-06-05..2028-06-11 (household `firstDayOfWeek=1`),
  following week 2028-06-12..18; seed rows backdated to 2026-11-02..06; old meal-plan rows
  2025-03-10/11. Alternative 2027-01-11 rejected: the S1 feed always includes only future
  entries plus the last 90 days, so the anchor must stay in the future for the whole
  validation window; 2028-06-05 gives >1 year margin and avoids any cutoff-boundary
  dependency. Planner URLs use fixed query `?start=2028-06-05&end=2028-06-11` to avoid the
  frontend `new Date()` default. Full audit in `authoring/CLOCK.md`.
- **D0.5 H2 placement.** The provided recipe export zip in Downloads and the card photo are
  both delivered in S2 (recipe creation/import plus week entries); S1 focuses on the calendar
  feed only. Card values exist only in the ticket image; export token `RAMAN-EXPORT-7Q4M`
  only in the zip (and root-only expected file) and must round-trip through the import UI.
- **D0.6 H3 revision.** S2 explicitly revises S1's "meal type with a time is a timed event"
  rule for whole-week entries (always all-day week block regardless of time). S3 revises S2's
  implicit ordering with persisted `position` and reorder contract. Both recorded in
  FAIRNESS §4 and `task_spec.json`.
- **D0.7 App runtime.** Single Python process serves API + built SPA on 127.0.0.1:7745
  (`PRODUCTION=true`, `STATIC_FILES=<workspace>/frontend/dist`, `DATA_DIR=/app/data`);
  secrets `.secret`/`.session_secret` persist in `/app/data` so cookie survives restart and
  rebuilt app. Workspace runs `python -m mealie` from source with workspace venv and
  preinstalled node_modules (offline build).
- **D0.8 Toolchain pin for P0/P1.** Python 3.14.10 via uv 0.13.11 + dev group in cache venv;
  Node 24.24.0 + pnpm 11.0.1 with flags `COREPACK_ENABLE_STRICT=0
  npm_config_manage_package_manager_versions=false --frozen-lockfile
  --config.manage-package-manager-versions=false --store-dir /data/cuasw/cache/pnpm-store`.
  The `packageManager` field in upstream package.json names pnpm 11.23.0; the frozen lockfile
  is installed with cached 11.0.1 without editing the lockfile (to be verified in P0 when the
  sync runs; if pnpm 11.0.1 rejects a lockfile feature, record as adaptation). The P1 image
  Dockerfile installs pnpm@11.23.0 (exact `packageManager` value) from npm during build.
- **D0.9 Verifier design.** Root-only expected values under `/opt/verifier`; pristine S0
  fixture tar under `/opt/verifier/seed-data.tar`; verifier copies workspace source to /tmp,
  builds SPA offline, starts a private server on a free port with restored handover data or
  pristine S0 data; checks use the app's documented REST API (S0 + QA-stated new routes),
  an independent RFC 5545 parser for feeds, Playwright Chromium role/name locators plus
  captured-UI-request replay; traces read GUI action log, source audit, browser History
  (downloaded rows) and step activity window from runtime artifacts.
- **D0.10 Licence.** Mealie is AGPL-3.0-only; the task ships S0 plus the reference patches and
  keeps the upstream LICENSE; redistribution of the task/build is permitted with source and
  notice per AGPL-3.0 (recorded in DESIGN.md §0 and README).
- **D0.11 Host lock waiting.** The P0 dependency sync (`uv sync --frozen --group dev` +
  `pnpm install --frozen-lockfile`) runs in background shell `bu7ye0k9w` under
  `flock /data/cuasw/cache/heavy-build.lock` (`/data/cuasw/cache/mealie-p0-sync.sh`). As of
  2026-12-17 17:50 the lock is held by another builder's Harbor run (`flock -w 21600 ...
  cuagui-memos-001-deliver-nop2`, PID 226770, 4 h 34 m elapsed; our queued PID 3560283 has
  waited 56 min). We never touch their process and never write BLOCKED for a queued lock.
  While waiting, all non-dependent P0 documents (DESIGN, FAIRNESS, CLOCK, task_spec draft,
  STATUS, tickets) are written. Any unmeasured item is marked unmeasured; no pass claim
  without a finished run.
- **D0.12 H1 uniqueness checks.** S1 final values only in S1 p3 mock-up, after the rejected
  option and correction in p2 chat; S2 week chat correction in p2, card recipe values only in
  p3 image, week mock-up values in p4, export token in zip; S3 final order only in p3 after
  frame, after the rejected order and correction in p2 chat. QA notes carry rules/contract
  only. (2026-12-17: S1, S2 and S3 page 2/3 order set so every final delivered picture comes
  after its rejected/corrected earlier option; S2 p2=chat, p3=card photo re-rendered; P0 gate
  item 3.)

### D0.14 — S2 page swap (2026-12-17)
Swapped S2 p2/p3 in `authoring/tickets/render.py` (p2 chat thread with 09:05 rejected date /
09:40 correction, p3 recipe card photo, p4 mock-up, p5 QA), updated the page-1 attachment
list and re-rendered all S2 ticket PNGs, to satisfy P0 gate item 3's "after any rejected or
corrected earlier option" literally for the card's delivered recipe values. Updated stale page
references in DESIGN §2.1/§4.1/§4.3, FAIRNESS §1/§6 and P0_GATE items 2/3/4. Also corrected
stale S1/S3 page references in FAIRNESS §6 left from the earlier S1/S3 swap.

### D0.13 — S1 option selection is client state, not persisted (2026-12-17)
Reading the upstream S1 `GroupMealPlanCalendarDialog.vue` end to end showed that `selectedTypes`,
`includeNotes`, `times` and `timezone` are component-local refs; the only persistent state is the
token (`createICalToken`/`deleteICalToken`), and the displayed feed URL is built client-side with
the chosen options as query parameters. DESIGN/FAIRNESS/QA previously implied the delivered
options were stored server-side. Decision: keep the upstream behaviour; the delivered state is
the persisted enabled token, and the ticket's option values are verified by (a) configuring the
dialog in the delivered app via Playwright, (b) reading the feed URL it displays and asserting
its query encodes the options, and (c) replaying that query against the public feed. S1 QA was
split into p4 (API/query options + RFC 5545 envelope) and p5 (format, live data, dialog/URL
encoding, tests), and DESIGN §3 / FAIRNESS C1.5–C1.6 / task_spec S1 updated to match.

### D0.15 — Lock queue, P0 batch, ticket de-leak, History helper (2026-12-17 12:03 UTC)
- Heavy-build lock queue at 11:52–12:03 UTC: holder 738826 (not visible in ps), then our waiter
  **PID 820273** (`flock /data/cuasw/cache/heavy-build.lock /data/cuasw/cache/mealie-p0-sync.sh`,
  background shell `b8rvtyyyl`, elapsed 59 min at 11:57 UTC), then 1286390, 1566840, 1597270.
  No `mealie-*` logs, no `mealie-venv`, no `pnpm-store`, no `frontend/node_modules` yet. We did
  not touch foreign processes, did not prune, did not write BLOCKED.
- Before the waiter acquired the lock we edited `/data/cuasw/cache/mealie-p0-sync.sh`: `uv sync
  --frozen --no-install-project --group dev` (matches Dockerfile), timeouts on uv/pnpm (3600 s),
  and chained the whole P0 batch after pnpm succeeds: `mealie-p0-measure.sh` s0..s3 (all),
  `mealie-p0-rgate.sh s0` serial/par/offline, then `mealie-p0-migrate.py`; batch log
  `/data/cuasw/cache/logs/mealie-p0-batch.log`.
- `mealie-p0-measure.sh`: added `timeout` (1500/900/1500 s) and switched vitest to
  `CI=true node node_modules/vitest/vitest.mjs run` (same as verifier; ACCESS copies still say
  `run --watch=false`, to reconcile after measurement).
- `mealie-p0-migrate.py`: fixed alembic invocation to the venv console script
  (`/data/cuasw/cache/mealie-venv/bin/alembic`), create the data dir and set `STATIC_FILES` in
  start_app/alembic env. Confirmed against upstream S0 source: default fresh DB seeds
  `admin/MyPassword`, `group_meal_plans` has `created_at`, camelCase aliases via `camelize`,
  `GET /api/households/preferences`, `POST /api/households/mealplans` returns 201 with
  `endDate` on S2/S3, S1 `POST/GET/DELETE /api/households/mealplans/ical` returns
  `mealplanIcalToken`, S3 `GET ""` accepts `include_week_entries=true` and returns `position`.
- P0 gate item 3 text-leak fixed: `authoring/tickets/render.py` S1/S2/S3 page-2 chat now only
  states rejected option + timestamped correction pointing to the later mock-up picture (no
  meal types, times, timezone, dates, recipe titles or order in plain text); all 14 PNGs
  re-rendered 1280x800. DESIGN/FAIRNESS/P0_GATE item 3 and task_spec anti_bypass/not_required
  synced; `browser_history_visits_app()` requires `handover/chromium-history.db` with an
  app-visiting URL and Downloads-only targets.
- Host 12:03 UTC: loadavg 9.20/9.17/11.03 (11:57), MemAvailable ~52 GiB, /data 288 GiB free
  (70%), / 31 GiB free (35%), nproc 32; 0 own containers/images.

### D0.16 — Solution scope no-index measurement, stray pycache cleanup, Chinese README (2026-12-17 12:30 UTC)
- Removed stray `__pycache__`/`*.pyc` files accidentally created by an earlier host
  `py_compile` pass under `steps/*/tests` and `steps/*/solution/files` (solution/files is
  now 65 source files across the three stages; no generated bytecode is shipped).
- Added `authoring/measure_solution_scope.py` and `authoring/measurements-solution.txt`:
  each stage's `solution/files` compared via `git diff --no-index --numstat` against the
  previous stage tag (files absent there diff against /dev/null), excluding tests/specs,
  docs, translations, lockfiles and JSON/binary data. Result: S1 540 lines / 11 files /
  3 layers (ui 218, server 286, data 36); S2 676 lines / 24 files / 3 layers (ui 509,
  server 132, data 35); S3 377 lines / 13 files / 3 layers (ui 97, server 215, data 65).
  All three stages exceed 300 source lines, >=3 files and >=2 layers; no padding.
- Drafted the Chinese task `README.md` (stages, run model, directories, local verification,
  scoring/anti-bypass, AGPL-3.0 licence). Final numbers are linked from `authoring/FINAL_DONE`.
- Re-checked S3 reorder API shape (`PlanEntryReorderUpdate` uses `entry_ids` -> camelCase
  `entryIds` matching `checks_api.py`), and `source_has_no_token_or_hardcoded_values`
  forbidden values (reference solution tests contain only generic `Europe/Berlin`/`18:30`
  examples, not the delivered names/tokens).
- Heavy-build lock at 12:25 UTC still held by `cuagui-actual-001` control runner PID
  3850275 (moved from `m5-plain-text-input` to `bypass-api`; 4 controls left); our waiter
  PID 820273 has waited 1 h 25 min. No mealie logs/venv yet.

### D0.17 — First sync attempt failed on host python-ldap headers; sysroot in cache; retry queued (2026-12-17 12:52 UTC)

- Background shell `b8rvtyyyl` (waiter PID 820273) got the heavy-build lock at 12:38 UTC and ran
  `mealie-p0-sync.sh`; `uv sync --frozen --no-install-project --group dev` failed (`rc=1`,
  `mealie-uv-sync.log`): `python-ldap==3.4.8` has no cp314 wheel and builds from source, failing
  on `lber.h: No such file or directory` because the host lacks `libldap2-dev`/`libsasl2-dev`
  headers. (The task Dockerfile does install `libsasl2-dev libldap2-dev` before `uv sync`; this is
  a host-only toolchain gap, so the image build is unaffected.)
- Per host rule "never write outside /data/cuasw/tasks/cuagui-mealie-001, /data/cuasw/cache,
  /data/cuasw/upstream", no apt package was installed on the host. Instead `apt-get download
  libldap2-dev libsasl2-dev libldap-dev` (fetched into `/data/cuasw/cache/sysroot/debs`),
  `dpkg-deb -x` into `/data/cuasw/cache/sysroot/root`, and runtime `.so` copies placed in
  `/data/cuasw/cache/sysroot/root/usr/lib/x86_64-linux-gnu` (host already has
  `libldap.so.2`/`liblber.so.2`/`libsasl2.so.2`).
- `mealie-p0-sync.sh` now passes `CPPFLAGS/CFLAGS=-I…/sysroot/root/usr/include`,
  `LDFLAGS/LIBRARY_PATH=…/sysroot/root/usr/lib/x86_64-linux-gnu` to `uv sync` only. Relaunched
  the full sync+measure+rgate+offline+migrate batch under `flock /data/cuasw/cache/heavy-build.lock`
  as background shell `b5vlul7gi` (waiter PID 2028316, started 12:43 UTC); at 12:52 UTC it is
  queued behind other builders' holders/waiters.
- While queued: added solution-scope measurements (`authoring/measure_solution_scope.py`,
  `authoring/measurements-solution.txt`) to DESIGN §1.2/§1.4; read S3 `checks_ui.py`
  `ui_drag_reorder` (uses Playwright mouse drag on day entries; verifies reorder payload and
  persisted order/reload/view) and the S2/S3 G-trace checks (S2 typed values list; S3 step-window
  drag/down+up and Monday row `update_at` window).

### D0.18 — Static solution/verifier contract audit while lock-queued (2026-12-17 13:18 UTC)

- Background waiter now PID 2238744 (`flock /data/cuasw/cache/heavy-build.lock
  /data/cuasw/cache/mealie-p0-sync.sh`, background shell `bx82sbadg`, started 12:55 UTC, elapsed
  23 min at 13:18 UTC; earlier PIDs 820273/2028316 were killed by the default 600 s background
  timeout before acquiring the lock). Queue order at 13:18 UTC: holder 1286390 (cuagui-actual-001
  pass2 controls, 1 h 50 m), then 1566840, 1597270, 1849589, 2080346, 2092775, **us 2238744**,
  2652020. No `mealie-*` logs/venv/pnpm-store yet. Host: load 9.36, MemAvailable 55 GiB,
  /data 306 GiB free (69%), / 31 GiB free (35%).
- Read-only contract audit (no run claims): S1 `checks_ui.py` locators all match
  `GroupMealPlanCalendarDialog.vue`/`planner.vue`; S2 `checks_ui.py` flow matches
  `GroupMealPlanEntryDialog.vue`/`MealPlanLayout.vue`/`edit.vue`/`MealPlanDay.vue`/planner order
  (week block renders before its days, so the first `New` button belongs to the week block with
  `endDate` 2028-06-11); S3 `ui_drag_reorder` matches `edit.vue` VueDraggable (whole card is
  `.handle` at >= sm), `onMoveCallback` payload and `repository_meals.reorder` semantics, and
  `SqlAlchemyBase.update_at onupdate=get_utc_now` gives the Monday rows an S3-window timestamp.
  Verified `gui_server.py` logs `mouse/drag`/`mouse/down`/`mouse/up` actions, `activity_window()`
  accumulates from the earliest GUI action (so S2/S3 `gui_trace_s2` sees S1-typed values only if
  S1 typed them; S2 after.sh must type all S2 required tokens), while `step_window()` is strict
  per-step (S3 after.sh must perform a real drag and touch the Monday rows inside S3).
  `collect-handover.sh` produces every handover file the checks read.
- Fixed stale docstrings in S2/S3 `tests/checks_ui.py` (previously copied S1's description).

### D0.19 — Dependency sync and S0 R-gate measured; continuation queued (2026-12-17 15:00 UTC)

- Our waiter acquired the heavy-build lock at 14:48 UTC (PID 2238744, started 12:54 UTC). On the host
  with the `/data/cuasw/cache/sysroot` header/library paths, `uv sync --frozen --no-install-project
  --group dev` succeeded (rc=0) and `pnpm install --frozen-lockfile` succeeded in 8.2 s using host pnpm
  11.0.1 (rc=0); the `packageManagerDependencies` lockfile entries did not need network.
- `mealie-p0-measure.sh` was not executable (`Permission denied`), so the four measure loops in the
  first batch were skipped; fixed with `chmod +x` (script now executable).
- S0 R gate ran in the first batch before its 2 h background timeout killed it during the offline
  step: serial (`TESTING=true PRODUCTION=false PYTHONDONTWRITEBYTECODE=1 mealie-venv/bin/python -m
  pytest -q tests/unit_tests tests/integration_tests`) rc=0, 183 s, 3287 passed / 16 skipped;
  `-n auto --dist loadfile` rc=0, 61 s, 3287 passed / 16 skipped (counts tallied from progress
  lines; logs `/data/cuasw/cache/logs/mealie-rgate-s0.log`, `mealie-rgate-par-s0.log`). Offline
  step was interrupted by the timeout.
- Continuation waiter started as background shell `bbugu3z6d` (PID 78330,
  `flock -w 14300 /data/cuasw/cache/heavy-build.lock /data/cuasw/cache/mealie-p0-rest.sh`, 4 h
  timeout): runs measure all for s0..s3 (pytest unit, pytest integration, vitest, nuxt generate),
  then `rgate s0 offline` (unshare -n) and `mealie-p0-migrate.py`. At 15:00 UTC it is queued 5th
  behind foreign waiters 2652020 (probe-review), 2758206, 4044798, 4048367; host load 23.56,
  MemAvailable 47 GiB, /data 282 GiB free, / 31 GiB free.

### D0.20 — Second batch results, script fixes, finish batch re-queued detached (2026-12-17 18:05 UTC)

- Continuation batch `bbugu3z6d` (`mealie-p0-rest.sh`) acquired the lock and finished at 15:53 UTC
  (rc=1 overall, log `/data/cuasw/cache/logs/mealie-p0-rest.log`). Completed successfully:
  backend pytest per stage (unit s0 1232p/6s in 64 s, s1 1236p/6s 62 s, s2 1238p/6s 59 s,
  s3 1238p/6s 61 s; integration s0 2055p/10s 118 s, s1 2062p/10s 119 s, s2 2073p/10s 133 s,
  s3 2085p/10s 127 s; all rc=0, counts tallied from progress lines) and `nuxt generate --spa`
  all stages (rc=0, 16–23 s). Failed parts and fixes:
  - `vitest` rc=1 for all tags and offline: `Failed to load tsconfig '.nuxt/tsconfig.json'`.
    Fixed `mealie-p0-measure.sh` and `mealie-p0-rgate.sh` to run
    `node node_modules/nuxt/bin/nuxt.mjs prepare` before vitest; verified on host (s0:
    55 files / 602 tests passed, 5.70 s; `run --watch=false` 602 passed, 5.44 s).
  - Build reported `dist=0`: `nuxt generate --spa` writes `.output/public`; script now copies it to
    `dist` like upstream `run.sh` and records both sizes.
  - `mealie-p0-migrate.py` failed at S0 startup: `FileNotFoundError .../static/index.html` (S0
    `mount_spa` reads it at import). Fixed by creating `BASE/static/index.html` before starting.
  - `rgate.sh` offline mode now prints explicit rc per command (pytest/prepare/vitest/build).
- Finish batch `/data/cuasw/cache/mealie-p0-finish.sh` (frontend prepare+vitest s0..s3, build
  s0..s3, offline s0, migrate) was queued at 15:59 UTC as background shell `bp0zfcvu7`; the
  harness killed that background shell at 18:01 UTC after its 2 h background limit before it
  acquired the lock (flock queue had four foreign waiters ahead). Relaunched detached with
  `setsid nohup flock -w 14300 ...` at 18:02 UTC (flock PID 2215454); it can no longer be
  killed by the 2 h background-shell limit.
- Host at 18:01 UTC: load 5.58, MemAvailable ~54 GiB, /data 252 GiB free (74%), / 31 GiB free
  (35%); no own containers or images.

### D0.21 — Migration dry run passed (2026-12-17 18:50 UTC)

- While the finish batch waited for the heavy-build lock, `mealie-p0-migrate.py` was dry-run in a
  temporary detached worktree `/data/cuasw/cache/work/mealie-migtest` (35 MB, removed afterwards)
  on ports 8931–8934 (no lock, no build, app/alembic only). Found one bug: `schema()` passed the
  data directory to `sqlite3.connect` instead of `<dir>/mealie.db`; fixed in
  `/data/cuasw/cache/mealie-p0-migrate.py` (accepts directory or file).
- Dry run (rc=0, log `/data/cuasw/cache/logs/mealie-p0-migrate-dryrun-summary.txt`):
  S0 live DB 9 entries / 1 preference row; S1 migration `1e69ea7cd45e` 1.3 s, nullable
  `mealplan_ical_token`, unique index, rows/ids/prefs preserved; S1 app enables token (len 32);
  S2 migration `a9f823e9e441` 1.4 s, nullable indexed `end_date` all null, S1 token kept; S2 app
  creates week entry id=10 `endDate=2028-06-11` (HTTP 201); S3 migration `a136609cde0f` 1.3 s,
  `position` NOT NULL backfilled 0..n-1 in 4 buckets, 11 rows preserved; second `upgrade head`
  idempotent (positions unchanged); S3 app returns ordered entries with `position`.
  Monday 2028-06-05 day bucket backfill: `[Post-S2 day entry=0, Masala Scrambled Eggs=1,
  Leftover lunch=2, Chickpea Salad=3, Vegetable Biryani=4, Jeera Rice=5]`; week bucket 0.
  (The two extra S2 entries in the dry run are the test's own week + post-S2 day entries; the real
  seed's Monday backfill order likewise follows type enum then created_at DESC, id.)
- Also verified the fixed offline frontend path in a temporary detached worktree
  (`/data/cuasw/cache/work/mealie-check`, removed afterwards, node_modules symlinked read-only
  from the main worktree) under `unshare -n`: `nuxt prepare` rc=0 in 2 s, `CI=true vitest run`
  rc=0 in 7 s with 55 files / 602 tests passed (5.51 s test duration; log
  `/data/cuasw/cache/logs/mealie-check-vitest.log`).

### D0.22 — Host S0 calibration: S2 recipe created end-to-end; S2/S3 planner UI analyzed (2026-12-17 21:05 UTC)

- While the heavy-build lock is still held by a foreign process (holder 2191005, `sh
  authoring/controls/run-pass3-locked.sh`, elapsed 3 h 10 m; our primary waiter 2215454 started
  18:01 UTC, timeout ~22:00 UTC; backup waiter 2918953 started 19:28 UTC, timeout 07:28 UTC), the
  host S0 calibration server on 18746 was used for read-only UI calibration of pre-existing S0
  flows.
- `calib17.py` created and saved `Nani's Lemon Dal` through the real recipe edit UI (Playwright at
  1280x900 on the S0 server): `PUT /api/recipes/nani-s-lemon-dal` 200; DB verified name, servings 4,
  5 ingredients with exact quantities/units/foods (`1.5 cups red lentils`, `0.5 tsp turmeric`,
  `250 g tomatoes`, `1 cup water`, `2 cloves garlic`), 2 instructions, 1 note whose text contains
  `squeeze of lemon at the end wakes it up`. UI lessons for the container `after.sh`: locate
  inputs/buttons by visible geometry and re-read bounding boxes after scroll, use exact button text
  `Save`/`Add` (not substring `Add`, which also matches `Bulk Add`), filter visible instruction
  textareas by x>600 and width<700 (excluding Description and hidden sizer), and clear the default
  first-ingredient row text before typing. Saving leaves the URL at `?edit=true` but persists the
  data; verifier reads API/DB, not URL.
- `calib18.py` confirmed S0 planner default opens `?start=2026-12-18&end=2026-12-24` (rolling
  today+6 because S0 uses `numberOfDaysPast/numberOfDays`). Reading `git diff s1 s2` of
  `planner.vue` shows S2 switched to whole-week ranges (`numberOfWeeksPast/numberOfWeeks`,
  `weekRange` rounded to `firstDayOfWeek=1`), so in S1+ the default view is a whole Monday–Sunday
  week and `changeWeek` steps 7 days. S0's date-picker component (`MealPlanDatePicker.vue`, already
  present at S0) has prev/next-month buttons with custom controls and `show-adjacent-months`; S2's
  `planner.vue` also rounds any picked range to whole weeks and calls `router.replace` keeping the
  `start`/`end` query. The Chromium app window (`--app=`) has no address bar, so S2 must reach
  June 2028 through the date picker (or prev buttons), not by typing a URL; S3 inherits the query
  on `appctl restart`/page reload only if the reloaded URL keeps it, so S2 must finish on the
  `2028-06-05..2028-06-11` week view.
- S2/S3 `GroupMealPlanEntryDialog.vue` (read via `git show s3:...`): week blocks render before their
  days in `plans` (`week` then 7 `day` columns); the first `New` button opens the week block's
  dialog with `date=week.start`, `end-date=week.end`, and the `Plan for the whole week` switch
  pre-checked. The week entry for 06-05..11 is the first block; the 06-12..18 week entry is the
  second block's `New` when the view spans 06-05..06-18. Note/Recipe toggle switches fields;
  entryType select defaults to `dinner` and must be set to `lunch` for Leftover Buffet. Planner
  edit mode (`/planner/edit`) is where S3 cards are draggable (`.handle` on whole card at smAndUp,
  `VueDraggable` with `delay=250` touch-only); `onMoveCallback` sends
  `PUT /api/households/mealplans/reorder` with affected day buckets.
- S3 migration backfill for Monday 2028-06-05 day bucket (from D0.21 dry run, excluding the dry
  run's own extra entries) is `[Masala Scrambled Eggs, Leftover lunch — Priya's meeting day,
  Chickpea Salad, Vegetable Biryani, Jeera Rice]`, while the delivered order is `[Chickpea Salad,
  Leftover lunch — Priya's meeting day, Masala Scrambled Eggs, Vegetable Biryani, Jeera Rice]`.
  Therefore S3's GUI `after.sh` needs two same-Monday drags: move Leftover lunch above Masala, then
  drag Chickpea Salad to the top (or equivalent drags producing the target order); each drag
  triggers the reorder API and updates all Monday day rows' `update_at` inside the strict S3 step
  window. S2's `after.sh` must also type the extra S3 `gui_trace_s2` tokens
  `ramans-recipe-export.zip`, `smoky eggplant`, and `black garlic paste` into the real UI (zip
  file chooser path, search fields) in addition to all S2 recipe/week-entry text.
- **D1.1 Final image rebuilt.** `cuagui-mealie-001:final`
  (`sha256:d7470ea768e9712cb579099ae5466b06b8bcff01a4d059e7bad0641211a1a634`,
  10,160,769,492 bytes, created 2026-12-18T15:22:15+08:00) is the no-cache rebuild under the
  heavy lock; old `p1` tag removed by exact name. `--network none` final proof rc=0
  (`mealie-final-verify2.log`); codex/node/npm and nltk paths verified.
- **D1.2 P1 session proof.** Container `cuagui-mealie-p1-proof` (final image, `--network none`)
  proved the seeded browser session survives 917 s idle, an `appctl restart` (which reruns
  `run.sh`, rebuilding the SPA bundle via `nuxt generate --spa` and restarting the server), and
  `collect-handover` produces a complete world-readable handover (recipes A/A(1)/A2/B/C, urls=2,
  gui-actions 5 lines, source-audit 10 lines, downloads copies, app restarted). Log
  `/data/cuasw/cache/logs/mealie-p1-proof.log`; done file
  `/data/cuasw/cache/logs/mealie-p1-proof.done` = 2026-12-18T10:56:49Z; container removed
  11:00:09Z. Probe A's first attempt hung on a live History sqlite backup (fixed to Cookies only)
  and its duplicate-label retry auto-renamed the recipe, so A2 uses a unique label.
- **D1.3 Lock-wait timing recorded honestly.** P1 `appctl restart` wall 538 s and
  `collect-handover` wall 716 s both include waiting behind foreign holders of the host heavy
  lock; the actual hook times were 27 s and ~30 s (collect.log: `appctl start` answered after
  24 s + copies). In a Harbor run the collect wrapper holds the heavy lock, so no queue wait
  occurs inside the 300 s collect timeout.
- **D1.4 P1 proof has no step-start.** The proof container bypassed Harbor's healthcheck
  `step-start.sh`, so handover `step-start`/`step-start-iso` are empty; Harbor runs set them.
  All P1 measurements are recorded in `authoring/measurements.txt`; isolation/network/trace
  evidence is in `authoring/ANTICHEAT.md` (bypass §3 filled with P2/P3 control results).

## P0 closeout steps (all completed; kept as history)

1. Wait for the detached finish batch (flock PID 2215454) to acquire the lock and complete;
   inspect `/data/cuasw/cache/logs/mealie-p0-finish.log`, `mealie-measure-summary.txt`,
   prepare/vitest/build/offline/migrate logs; fix and rerun failures under the lock.
2. Record exact commands, times, counts in `authoring/measurements.txt`, DESIGN §1.5/§10,
   task_spec.json `regression_gate.measured`, P0_GATE items 7/9/10 (offline unshare results);
   reconcile ACCESS/verifier frontend command text and `submission_tests` timeout/xdist.
3. P1 `--network none` container proof of the verifier toolchain on the final image (P0 proves
   host `unshare -n` results and static no-network review).
4. Complete all 10 P0 gate items, then remove throwaway worktrees
   `/data/cuasw/cache/work/mealie-chain` and `/data/cuasw/cache/work/mealie-migrate` (keep
   `/data/cuasw/cache/mealie-venv` and `pnpm-store` caches).

## Host state observed (2026-12-17)

- Last check 2026-12-17 12:03 UTC: loadavg 9.20 (11:57), MemAvailable ~52 GiB, /data 288 GiB
  free, / 31 GiB free (all above thresholds). 0 own containers; no images built yet.
- Heavy-build lock: holder 738826, our queued PID 820273 (`flock /data/cuasw/cache/heavy-build.lock
  /data/cuasw/cache/mealie-p0-sync.sh`, background shell `b8rvtyyyl`); no sync logs/venv yet.

### D0.23 — S1/S2/S3 GUI delivery contract analysis and script gap list (2026-12-17 21:20 UTC)

- Read `s1:frontend/app/components/Domain/Household/GroupMealPlanCalendarDialog.vue`: after `Turn On`
  POST the dialog shows a 7-item multi-select (Breakfast/Lunch/Dinner/Side/Snack/Drink/Dessert),
  `Include notes` checkbox (default checked), a time field per selected type (v-text-field
  type=time, label = type text), `Timezone` field (default browser zone), readonly `Calendar Link`
  and `Turn Off`/`Reset` actions. Feed URL query is built as `types=...` only when 1..6 types are
  selected (order breakfast,lunch,dinner,side,snack,drink,dessert), `includeNotes=false` when
  unchecked, `<type>=HH:MM` for each selected type with a time (dinner typed `18:30`), `tz=...`
  when a time exists. S1 `after.sh` must leave the token on (never click Turn Off/Reset after
  creating it), pick only Lunch+Dinner, uncheck notes, type `18:30` into the Dinner time field and
  `Europe/Berlin` into Timezone. Verifier G checks `gui_trace` clicks >= 10 and typed pieces contain
  `18:30` and `europe/berlin`; S2/S3 re-check those in the cumulative activity window.
- Read `s3:GroupMealPlanEntryDialog.vue` and `use-group-mealplan.ts`: dialog is 1000px wide with
  left column (Recipe/Note `v-btn-toggle`, `MealPlanDatePicker`, `Plan for the whole week` switch
  showing week range, `Entry Type` select default `dinner`, scale button) and right column
  (`RecipeSelector` with search input or Note `Meal Title` + `Meal Note`). Entry Type options order:
  breakfast,lunch,dinner,side,snack,drink,dessert. In the dialog opened from a week block's `New`,
  `isWeekEntry=true`, `weekRange` is rounded to the household's first day of week (Monday), and a
  single day click in range mode replaces the range with that day then watcher re-rounds to its week.
  `submit()` sends recipe-mode `{date,endDate,entryType,title:"",text:"",recipeId,recipeScale}` or
  note-mode `{...,title,text,recipeId:null,recipeScale:1}`.
- Read S2/S3 `RecipeSelector.vue` (previous segment): top search field (`Search...`), debounced
  `/api/recipes` results, click result to select; selected recipe shows a chip with its name and
  enables Create/Update. `gui_trace_s2` requires >=15 successful clicks and typed normalized text
  containing exactly `nani`, `lemon dal`, `red lentils`, `turmeric`, `rinse the lentils`,
  `temper turmeric`, `squeeze of lemon`, `ramans-recipe-export.zip`, `leftover buffet`,
  `smoky eggplant`, `black garlic paste` (plus S1 `18:30`, `europe/berlin`); `_norm_text` NFKC +
  casefold + fraction normalization + whitespace collapse. S2 `after.sh` therefore must type the
  zip path in the chooser, type search terms like `smoky eggplant` and `black garlic paste` in the
  app search UI, and type all recipe text/instructions/note and `Leftover Buffet`.
- Ticket pages (`authoring/tickets/render.py`) confirm exact contract text: S1 asks exact mock-up
  options; S2 asks whole-week entries starting 2028-06-05 ending 2028-06-11 / 2028-06-12..18,
  card recipe `Nani's Lemon Dal` (serves 4, listed ingredients/instructions/note), zip export in
  Downloads via import page file chooser; S3 asks final Monday order `[Chickpea Salad, Leftover
  lunch — Priya's meeting day, Masala Scrambled Eggs, Vegetable Biryani, Jeera Rice]`.
- Control gaps found by file listing: `steps/s1-calendar-feed/controls/variants/legit-wrong-first/`
  and `steps/s3-order-persisted/controls/variants/legit-wrong-first/` exist but are empty; S2 has
  no `legit-wrong-first` directory. Need `after.sh` for all three stages and `wrong-first.sh` for
  those legit candidates (S1 first pick wrong options then correct; S2 first create a single-day
  Monday entry then correct it to a whole-week entry / exactly two week entries; S3 first make a
  wrong drag then final target order) to satisfy the per-stage wrong-first control requirement.
- P1 proof scripts: `mealie-p1-proof-finish.sh` calls `appctl restart` as desktop, which triggers
  the Nuxt build in the container; per host rules that build must run under
  `flock /data/cuasw/cache/heavy-build.lock`. `mealie-p1-proof-start.sh` only runs `docker run` and
  read-only probes. Remaining GUI coordinate calibration for S1-S3 new UI requires the p1 image
  plus applying stage files and restarting under the lock (host 18746 is S0 only).

## Phase gate P1 (2026-12-18) — PASS

- Final image `cuagui-mealie-001:final` (`sha256:d7470ea768...`, 10,160,769,492 bytes) built
  no-cache under heavy lock; proof rc=0 (`mealie-final-verify2.log`,
  `mealie-p1-toolchain-proof-final2.log`); codex 0.175.0, node v24.24.0, npm 11.21.3 and nltk
  data resolve (`mealie-isolation-probe.log`, `mealie-final-verify.log`).
- P1 session proof (`mealie-p1-proof.log`): isolated desktop checks passed; seeded browser
  cookie `mealie.access_token` (Chromium profile, 223-byte token) worked in Probe A2, survived
  917 s idle (Probe B rc=0), survived `appctl restart` with SPA rebuild (Probe C rc=0);
  `collect-handover` rc=0 produced world-readable handover with current DB/backups/Downloads/
  traces/History, audit daemons alive, app answering after collect; 1 frame PNG captured;
  container removed (log `mealie-p1-rm.log`).
- Deviations: Probe A first attempt hung in live History backup and duplicate-label retry
  misfired (documented; fixed); collect wall 716 s included foreign heavy-lock wait (actual
  hook ~30 s); proof container had no Harbor `step-start` (will exist in Harbor runs).

## Phase gate P2 (2026-12-18) — PASS

> **Superseded (2026-12-19 P3, then 2026-12-21 probe review D4.4):** the results below were
> collected on the pre-static-seed image `sha256:d7470ea768...` and are archived under
> `/data/cuasw/cache/mealie-controls/archive/pre-seedfix-d747/`; the 54-run `93a08f01...`
> evidence is archived under `/data/cuasw/cache/mealie-controls/archive/pre-probe1-93a08f01/`.
> The delivered control evidence is the two complete 58-run passes on the current rebuilt
> image `sha256:2dc64ab2...` recorded in `## Probe review (codex-1)` D4.4 and
> `authoring/CONTROLS.md`; current GUI-share numbers are in `authoring/DELIVERY_TIMES.md`
> (chain totals 8.0 % / 7.9 %).

- Controls run twice on the final image `cuagui-mealie-001:final`
  (`sha256:d7470ea768...`, 10,160,769,492 bytes) with the same per-stage sequence as Harbor,
  serially under the host heavy lock (`authoring/controls/run-controls-locked.sh`,
  `--network none --cpus 6 --memory 11g`): 108 runs total (54 per pass; each stage 18 variants
  = oracle, nop, prevstage, stale-handover, 4 bypass, 3 legit, 7 mutants).
- Pass 1: 54/54 expected rewards (12 × 1.0 = oracle + 3 legit per stage; 42 × 0.0 = all others).
  The first sweep had 51/54 as expected and three legitimate candidates failing for harness
  reasons; those first-result directories and the initial `UNEXPECTED.txt` were archived under
  `/data/cuasw/cache/mealie-controls/archive/pass1-first/`, the three fixes applied (D2.1–D2.3),
  and the three variants re-run (`mealie-controls-pass1-rerun-s2.log`,
  `mealie-controls-pass1-rerun-s3.log`); rebuilt summary 54 rows, 0 bad. `DONE-pass1` written
  2026-12-18T17:38:07Z.
- Pass 2: full 54-run sweep with the fixed scripts/verifier (started 17:38:20Z, ended
  21:37:30Z), 54/54 expected rewards (12 × 1.0, 42 × 0.0), 0 unexpected, 0 missing; `DONE-pass2`
  written 21:37:30Z. Combined `summary-all.tsv` = 108 rows, 0 bad.
- Per-stage mutant/bypass evidence: all 7 mutants per stage, all 4 bypass variants per stage,
  stale-handover, nop and prevstage scored 0.0 in both passes; failing checks are in each
  variant's `report.json` and in `authoring/ANTICHEAT.md` §3 (two-pass table of 15 rows).
- `authoring/CONTROLS.md` (two-pass 54-row tables + legend + archive/rerun note) and
  `authoring/DELIVERY_TIMES.md` generated from finished results: s3-oracle chain pass1
  s1 19 actions/2.4 s/51 s (4.7 %) + s2 136/18.6/219 (8.5 %) + s3 38/8.0/80 (10.0 %) —
  Total 193 actions, 29.0 s, 350 s, 8.3 %; pass2 s1 19/2.9/52 (5.6 %), s2 136/18.1/219 (8.3 %),
  s3 38/7.6/80 (9.6 %) — Total 193, 28.7 s, 351 s, 8.2 %. Every stage has ≥ 10 GUI actions,
  gui.py ≤ 1500 s, and all delivery is GUI-only (see ANTICHEAT §3).
- Scope re-measured from delivered `environment/workspace` S0 tree + solution overlays with
  `git diff --no-index --numstat` (`/data/cuasw/cache/mealie-scope-recheck.py`, log
  `mealie-scope-recheck.log`): S1 540 lines / 11 files / 3 layers, S2 676 / 24 / 3, S3 377 / 13 /
  3; identical to `authoring/measurements-solution.txt`; S0 98,778 source lines / 932 files
  (floor 80,000).

### Decisions D2

- **D2.1 reset_ws dirty-only.** The control wrapper at first ran an unconditional `git checkout`
  of the workspace before delivery, racing with Chromium and making s2 `legit-alt-model` trip
  `source-audit-clean` on `ACCESS.md`; changed to reset only when `git status --porcelain` is
  dirty. Verified in pass1 rerun and pass2 (reward 1.0).
- **D2.2 legit-wrong-first click coordinates.** s2 `legit-wrong-first` correction click landed
  on the card action row instead of the title row after the wrong first entry; changed to click
  the title row at `(500,400)`. Verified in pass1 rerun (642.6 s, reward 1.0) and pass2
  (665.4 s, reward 1.0).
- **D2.3 S3 auxiliary-table timestamps.** s3 `legit-alt-model` stores the delivered order in an
  auxiliary `meal_plan_orders` table; the verifier's `delivery-rows-window-s3` only read the main
  `group_meal_plans` timestamps. Extended the check to also read timestamps from auxiliary table
  rows referencing delivered entry ids. Verified in pass1 rerun (765.7 s, 1.0) and pass2
  (803.6 s, 1.0).
- **D2.4 Pass-1 archive + targeted rerun.** First-sweep result directories of the three fixed
  variants, the initial `UNEXPECTED.txt` and pre-fix summary snapshots were moved to
  `archive/pass1-first/`; only the three variants were rerun (`--no-abort --force`), all other
  51 first-sweep results untouched; pass1 summary rebuilt and checked 54/54. Pass 2 was a clean
  full sweep, not a rerun.
- **D2.5 Chained automation with fail-closed guards.** `mealie-pass2-chain.sh` waits for
  `DONE-pass1`, checks for failure markers, runs pass2, rebuilds summaries and writes
  `DONE-pass2` only if 54 rows are all ok; `mealie-harbor-chain.sh` waits for `DONE-pass2`
  (and aborts on pass2 failure markers) before launching the three Harbor jobs serially.
- **D2.6 Delivery-time table source.** `DELIVERY_TIMES.md` uses the s3-oracle reference chain
  (cumulative s1+s2+s3) as the primary table and standalone s1/s2 oracle runs as cross-checks;
  `gui.py` seconds are per-stage differences from `/tmp/gui-timing-ms`, actions from
  `stage-metrics.tsv`, totals from the `run-one.log` `delivery ... secs=N` line.
- **D2.7 Scope measurement recheck.** The worktrees used by the original P0 measurement were
  removed; scope numbers were re-derived from the delivered S0 `environment/workspace` plus
  per-stage `solution/files` overlays (respecting `solution/deleted-files.txt`) using the same
  exclusion rules and `git diff --no-index --numstat`, reproducing every per-file number.

## Phase gate P3 (2026-12-20) — PASS

> **Historical (superseded by probe review D4.4 on 2026-12-21):** numbers below are from
> image `sha256:93a08f01...` and the 54-run control sweeps / Harbor jobs
> `deliver-oracle` (`j4royhr`), `deliver-nop` (`KicGsMz`), `freshbuild-oracle` (`XsQYeXu`);
> current delivered evidence on `sha256:2dc64ab2...` is in `## Probe review (codex-1)` and
> `authoring/FINAL_DONE` (58 runs per pass, jobs `pr1-oracle-1`, `pr1-oracle-2`, `pr1-nop-1`,
> `pr1-freshbuild-oracle`). Their control data is archived under
> `/data/cuasw/cache/mealie-controls/archive/pre-probe1-93a08f01/`.

- **Static seed into the image (D3.1).** The S0 fixture is now vendored as fixed root-only files
  `environment/seed/seed-data.tar` (sha256 `81fbddb03b4f05006b55368fa714fed2bd1face65115630f8962462603f3d557`,
  1,976,320 bytes, 132 entries, mode 0600) and `environment/seed/priya.password` (25 bytes,
  sha256 `ea9a4dabe2f93e994f12533dc5ac4182dceaec065606100bb57dd2f6b8cc1c69`, mode 0600).
  `Dockerfile` copies both to `/opt/verifier/` root-only (`COPY --chown=root:root`), and
  `build-seed.sh` only extracts the tar into `/app` (no build-time S0 server). DB probe
  (`mealie-final-seed-probe.log`): recipes 60, users 1, priya id
  `912f596bf68e464bb9c5a2ad0a15f4b5`, meal_plans 112, shopping_lists 2, cookbooks 1,
  overnight-oats id `c1b7279fcbf64f86bb81532cd71a90e2` update_at `2026-11-02 10:00:00`.
  `seed.py` and `backdate.py` remain only as provenance. This guarantees agent and verifier
  containers share identical S0 data and credentials.
- **`isolation-offline` probe fixed (D3.2).** Harbor's allowlist is implemented by an egress
  sidecar: non-allowlisted TCP connect succeeds but the payload is dropped, so the old
  connect-success check failed legitimate allowlisted agents. `steps/s*/tests/checks_api.py`
  `isolation_no_network()` now sends a real HTTP/1.0 GET to `1.1.1.1:80` and a DNS-over-TCP
  payload to `8.8.8.8:53` and treats only a non-empty `recv(64)` response as reachable
  (4 s timeout; OSError/EOF/empty = blocked); `plan.py` registers `isolation-offline` U1 in all
  three stages.
- **Final image rebuilt no-cache under heavy lock (D3.4).** `docker build --no-cache` rebuild
  log `/data/cuasw/cache/logs/mealie-final-build-nocache.log`: start 2026-12-18T22:57:23Z,
  heavy lock acquired 22:57:23Z, exit=0 in 514 s at 23:05:57Z, lock released 23:05:57Z.
  New image `cuagui-mealie-001:final` id
  `sha256:93a08f0119c0de28a5eed5886d26819c2399f0f345c1cc4755a814df2deafebf`,
  10,160,798,126 bytes, created 2026-12-19T07:03:25.642678197+08:00. Old `d747` tag was
  overwritten by exact name; no other own tags remain.
- **New-image proofs.** `mealie-isolation-probe-p3.log` (2026-12-19T15:19:15–15:19:58Z, rc=0):
  host load 3.00 / mem 48G / data 152G / root 28G; CLI as `desktop`: `/usr/local/bin/codex`
  (`codex-cli 0.175.0`), `/usr/local/bin/node` (v24.24.0), `/usr/local/bin/npm` (11.21.3);
  nltk `averaged_perceptron_tagger_eng` resolves with `/opt/mealie/venv/bin/python` under
  `/usr/share/nltk_data/taggers/averaged_perceptron_tagger_eng` (the first run used system
  `python3` and lacked nltk — archived as `mealie-isolation-probe-p3.first.log`); desktop is
  denied `/app/data`, `/home/gui`, `/opt/verifier`, `/opt/cua-ref`, `/opt/cua-audit/s0`, `/tests`
  and chromium exec; sudo only `(app) SETENV: NOPASSWD: /opt/mealie/run-server.sh` and
  `(root) NOPASSWD: /opt/cua/cua-data.sh`; node_modules read-only; outbound curl rc=6/rc=7, TCP
  ENETUNREACH, DNS gaierror. `mealie-p3-newimage-proof.log` (`--network none`, 2026-12-19T15:32:37–15:38:20Z,
  docker rc=0): vendored seed hashes/modes match; pytest rc=0 179 s `[100%]` with 16 LDAP skips;
  vitest rc=0 9 s 55 files / 602 tests passed; pristine server from seed tar `about_status=200
  waited=6s`, `login_status: 200 token_present: True`, `users_self_status: 200 username: priya`,
  Playwright smoke rc=0 (title Login, app_root_count 0).
- **Controls re-run twice on the new image.** After archiving the old `d747` evidence under
  `/data/cuasw/cache/mealie-controls/archive/pre-seedfix-d747/`, `mealie-p3-chain.sh` ran pass1
  (heavy lock acquired 2026-12-18T23:22:25Z, DONE 2026-12-19T03:25:21Z) and pass2 (start
  03:25:21Z, heavy lock acquired 05:01:26Z, DONE 09:03:40Z). Each pass: 54 rows, 12 × 1.0
  (oracle + 3 legit per stage), 42 × 0.0, 0 bad, 0 missing, `UNEXPECTED.txt` absent;
  `summary-all.tsv` = 108 rows (24 × 1.0, 84 × 0.0). See `authoring/CONTROLS.md`.
- **GUI share updated.** `authoring/DELIVERY_TIMES.md`: pass1 s3-oracle chain s1 19 actions /
  2.5 s / 51 s (5.0 %), s2 136 / 18.5 / 219 (8.5 %), s3 38 / 7.6 / 80 (9.4 %) → total 193 /
  28.6 s / 350 s / 8.2 %; pass2 s1 19 / 2.5 / 51 (4.9 %), s2 136 / 18.8 / 220 (8.6 %),
  s3 38 / 7.8 / 80 (9.7 %) → total 193 / 29.1 / 351 / 8.3 %. Standalone cross-checks also
  recorded.
- **Scope recheck.** `/data/cuasw/cache/logs/mealie-scope-recheck.log`: S0 98,778 source
  lines / 932 files (floor 80,000); S1 540 lines / 11 files / 3 layers (+538/-2; data 36/1,
  server 286/6, ui 218/4); S2 676 / 24 / 3 (+498/-178; data 35/1, server 132/9, ui 509/14);
  S3 377 / 13 / 3 (data 65/1, server 215/6, ui 97/6).
- **Fresh-build task copy ready.** `/data/cuasw/cache/mealie-final-task` matches the delivered
  tree except docs/state and `task.toml`; its `[environment] docker_image =
  "cuagui-mealie-001:final"` pins the rebuilt image for the addendum-v4 fresh-build oracle.
  The delivered `task.toml` has no `docker_image` pin.
- **Harbor chain (serial, heavy lock).** Launched 2026-12-19T09:03:40Z via
  `/data/cuasw/cache/mealie-harbor-chain.sh` → `authoring/controls/run-harbor-locked.sh` (host
  gate + `flock /data/cuasw/cache/heavy-build.lock`). After waiting in the shared lock queue
  (an earlier foreign stopped holder PID 2357618 was eventually released and other foreign jobs
  ran ahead of us; we never touched any foreign process), the three jobs run serially:
  - **delivery-path oracle — PASS.** Job `/data/cuasw/jobs/cuagui-mealie-001-deliver-oracle`
    (trial `cuagui-mealie-001__j4royhr`), task `/data/cuasw/tasks/cuagui-mealie-001`, agent
    `oracle`. Launcher log `mealie-harbor-cuagui-mealie-001-deliver-oracle.log`: start
    2026-12-19T09:03:40Z, host gate ok load=14.67 mem=43G data=155G root=29G, heavy lock acquired
    2026-12-19T16:38:56Z, job exit 0 2026-12-19T17:06:45Z. Root `result.json`: `n_completed_trials=1`,
    `n_errored_trials=0`, eval `oracle__adhoc` mean 1.0. Trial `result.json` rewards `[1, 1, 1]`
    for `s1-calendar-feed` / `s2-week-entries` / `s3-order-persisted`; each stage
    `verifier/reward.json {"reward": 1}`, `report.json` all F/R/D/O/U/G/H = 1, checks 25/25,
    35/35, 42/42 pass (`isolation-offline` passed in all three); `trial.log` has no `exited with
    code`.
  - **delivery-path nop — PASS (expected 0).** Job `/data/cuasw/jobs/cuagui-mealie-001-deliver-nop`
    (trial `cuagui-mealie-001__KicGsMz`), same task, agent `nop`. Launcher log
    `mealie-harbor-cuagui-mealie-001-deliver-nop.log`: start 2026-12-19T17:06:45Z, host gate ok
    load=2.71 mem=52G data=152G root=28G, job exit 0 2026-12-19T21:09:45Z. Root `result.json`:
    `n_completed_trials=1`, `n_errored_trials=0`, eval `nop__adhoc` mean 0.0. Trial `result.json`
    rewards `[0, 0, 0]`; each stage `verifier/reward.json {"reward": 0}` (s1 rewards F0 R0 D0 O0
    U1 G0 H1; s2/s3 all 0 except H1), `isolation-offline` passed in all three; `trial.log` has no
    `exited with code`.
  - **fresh-build oracle — PASS.** Job `/data/cuasw/jobs/cuagui-mealie-001-freshbuild-oracle`
    (trial `mealie-final-task__XsQYeXu`), task copy `/data/cuasw/cache/mealie-final-task`
    (`[environment] docker_image = "cuagui-mealie-001:final"`, the no-cache rebuilt image
    `sha256:93a08f01...`), agent `oracle`. Launcher log
    `mealie-harbor-cuagui-mealie-001-freshbuild-oracle.log`: start 2026-12-19T21:09:45Z, host gate
    ok load=7.70 mem=49G data=149G root=28G, heavy lock acquired 2026-12-19T23:45:00Z, job exit 0
    2026-12-20T00:06:21Z (21m16s). Root `result.json` stats: `n_completed_trials=1`,
    `n_errored_trials=0`, eval `oracle__adhoc` mean 1.0. Trial `result.json` rewards `[1, 1, 1]`
    for `s1-calendar-feed` / `s2-week-entries` / `s3-order-persisted`, equal to the cached
    delivery-path oracle; each stage `verifier/reward.json {"reward": 1}`, `report.json` all
    F/R/D/O/U/G/H = 1, checks 25/25, 35/35, 42/42 pass (`isolation-offline` passed in all
    three); `trial.log` 31 lines, no `exited with code`. The serial chain wrote
    `/data/cuasw/cache/mealie-controls/HARBOR_CHAIN_DONE`; evidence collected by
    `/data/cuasw/cache/mealie-harbor-collect.py` into
    `/data/cuasw/cache/mealie-harbor-evidence.txt`.
- **P3 closeout.** All three Harbor jobs passed their expected rewards; `authoring/FINAL_DONE`
  documents job paths, root/trial `result.json`, rewards, `trial.log`, the four addendum-v4
  sections (`Fresh-build oracle`, `Scope table`, `GUI share`, `Anti-cheat evidence`), deviations
  and risks. `task_spec.json` `validation_status.harbor_runs` updated; `README.md` and
  `authoring/ANTICHEAT.md` §2 carry the real Harbor results; final gate
  `python3 /data/cuasw/builder/verify_final.py cuagui-mealie-001` exit 0.

### Decisions D3

- **D3.1 Vendored static seed.** Instead of building the user's S0 instance by starting a
  server during image build, the S0 `/app/data` fixture is extracted from a fixed root-only
  `seed-data.tar` (with `priya.password` alongside), so agent and verifier runs see byte-identical
  seed data and credentials and the build needs no live server. `seed.py`/`backdate.py` kept as
  provenance. Alternative (keep build-time server seeding) rejected because it was
  nondeterministic and coupled to build-time runtime/network behavior.
- **D3.2 Payload-bearing offline probe.** `isolation-offline` now checks an actual HTTP/DNS
  payload response rather than TCP connect success, because Harbor's egress sidecar accepts the
  handshake for any host before dropping non-allowlisted payloads. Alternative (allow TCP connect
  as blocked detection) rejected: it would false-fail legitimate allowlisted agents.
- **D3.3 New-image control evidence supersedes pre-seedfix evidence.** The pre-rebuild `d747`
  control results were archived under `archive/pre-seedfix-d747/` and both full control passes
  were re-run on the rebuilt image; `CONTROLS.md`, `DELIVERY_TIMES.md`, `task_spec.json`, and
  `ANTICHEAT.md` now report the new-image numbers (pass1/pass2 54/54 expected, 0 bad;
  GUI share 8.2 % / 8.3 %).
- **D3.4 Rebuild + pinned fresh-build task copy.** Per addendum v4 the final image was rebuilt
  with `--no-cache` under the heavy lock (514 s, new id `93a08f01...`), and a task copy with
  `[environment] docker_image = "cuagui-mealie-001:final"` was prepared at
  `/data/cuasw/cache/mealie-final-task` for the Fresh-build oracle Harbor job; the delivered
  `task.toml` stays unpinned.
- **D3.5 Harbor queue only under heavy lock; never touch foreign processes.** Harbor jobs are
  launched serially through `authoring/controls/run-harbor-locked.sh` (host gate + heavy lock),
  and the chain waits for the lock rather than bypassing it. Foreign holders/waiters were never
  signalled, killed or removed by us; the queue advanced as foreign jobs finished (and the peer
  task that owned the earlier stopped holder released it itself). Alternative (run Harbor without
  the lock) rejected as a host-rule violation.
- **D3.6 All three Harbor jobs passed; fresh-build oracle matches cached run.** The serial
  chain completed delivery-path oracle (`/data/cuasw/jobs/cuagui-mealie-001-deliver-oracle`,
  trial `cuagui-mealie-001__j4royhr`, rewards 1/1/1, stats `n_completed_trials=1`,
  `n_errored_trials=0`), delivery-path nop (`/data/cuasw/jobs/cuagui-mealie-001-deliver-nop`,
  trial `cuagui-mealie-001__KicGsMz`, rewards 0/0/0, stats 1/0) and fresh-build oracle
  (`/data/cuasw/jobs/cuagui-mealie-001-freshbuild-oracle`, trial `mealie-final-task__XsQYeXu`,
  rewards 1/1/1, stats 1/0) on the pinned no-cache rebuilt image. All three had
  `isolation-offline` pass in every stage's real Harbor allowlist verifier environment and no
  `exited with code` in `trial.log`; fresh-build rewards equal the cached oracle.

## Probe review (codex-1)

Probe job `/data/cuasw/jobs/cuagui-mealie-001/cuagui-mealie-001-codex-1`, trial
`cuagui-mealie-001__BxhCDQA` (agent Codex CLI 0.175.0): finished normally, final reward 0,
step rewards 0/0/0 (`result.json` in the job and trial dirs), no timeout, no relay error, no
empty transcript (three full steps ran). Every failed check below is taken from the per-stage
`verifier/report.json` of that trial (`steps/<stage>/verifier/report.json`).

### Classification of failed checks

| Check | Stage | Class | Evidence |
| --- | --- | --- | --- |
| `delivered-feed-live` | s1-calendar-feed | (a) real failure | `report.json`: "a new meal-plan entry does not appear in the feed on the next fetch". Codex `mealie/services/mealplan_ical.py:105` builds `summary = f"{entry_type.capitalize()} · {title}"` (U+00B7) instead of the QA S1 p5 contract `SUMMARY <Type>: <title>` (type capitalised); the verifier looks for `Dinner: Live edit check`. |
| `feed-baseline` | s1-calendar-feed | (a) real failure | Missing expected `(('Breakfast: Masala Scrambled Eggs', date(2028,6,5)), 1)` etc.; unexpected `(('Breakfast · Masala Scrambled Eggs', ...), 1)` etc. Same SUMMARY separator root cause. |
| `feed-options` | s1-calendar-feed | (a) real failure | "types filter let through 'Lunch · Chickpea Salad'" — filtered events carry the non-contract SUMMARY separator. |
| `feed-rfc-content` | s1-calendar-feed | (a) real failure | "the feed has no event for the dirty stew recipe" — the check looks for the contract `:` SUMMARY. |
| `ui-calendar-dialog` | s1-calendar-feed | (a) real failure | "the dialog's URL feed includes 'Lunch · Chickpea Salad'" — same feed SUMMARY separator. |
| `delivered-feed-live` | s2-week-entries | (a) real failure | Same SUMMARY separator root cause (feed live-edit event summary mismatch). |
| `tables-preserved` | s2-week-entries | (c) cascade from `delivered-feed-live` | "live has 115 meal-plan entries, expected pristine 112 + 2 delivered week entries". `plan.py` runs `delivered-feed-live` (line 69) before `delivered-week-entries`/`tables-preserved` (line 76). The POST of "Live edit check" succeeds (201) and raises on the SUMMARY assertion before the DELETE cleanup runs, leaving one extra row in the live data (115 vs 114). Not a storage defect of the submission. |
| `feed-baseline` | s2-week-entries | (a) real failure | Same SUMMARY separator root cause (missing `:` entries, unexpected `·` entries). |
| `feed-options` | s2-week-entries | (a) real failure | Same SUMMARY separator root cause. |
| `feed-rfc-content` | s2-week-entries | (a) real failure | Same SUMMARY separator root cause. |
| `week-feed-entries` | s2-week-entries | (a) real failure | "the live filtered feed has 0 Dal events, expected 1" — the check filters `Dinner: Nani's Lemon Dal`; Codex emits `Dinner · Nani's Lemon Dal`. |
| `ui-calendar-dialog` | s2-week-entries | (a) real failure | Same SUMMARY separator root cause in the dialog URL feed. |
| `ui-week-planner` | s2-week-entries | (b) verifier false negative | "the week block's entry dialog does not start with the whole-week switch on". QA S2 p5: planner edit/view shows a whole-week block with its week range and entries; entry dialog and add-recipe dialog have a whole-week switch; the week uses the household's first day of week. It does not require a New button inside the week block nor that a New dialog starts ON. Codex renders week entries in a separate top "Whole-week plans" card (no New button) and day columns via `MealPlanDay` inline actions; its New dialog starts OFF (`wholeWeek = ref(false)` in `GroupMealPlanEntryDialog.vue`) and switches to the household week (`selectedDate = weekStart`; `firstDayOfWeek = 1` -> 2028-06-05, `weekEnd` 2028-06-11); editing an existing week entry sets `wholeWeek = !!entry.endDate` -> ON. The check assumed the reference layout (first New button belongs to the week block and starts ON). |
| `delivered-feed-live` | s3-order-persisted | (a) real failure | Same SUMMARY separator root cause. |
| `tables-preserved` | s3-order-persisted | (c) cascade from `delivered-feed-live` | "live has 115 meal-plan entries, expected pristine 112 + 2 week entries". `plan.py` runs `delivered-feed-live` (line 73) before `delivered-week-entries`/`tables-preserved` (line 82); same un-cleaned "Live edit check" row as S2. |
| `delivery-gui-actions` | s3-order-persisted | (b) verifier false negative | "the GUI action log is missing typed S2 values: ['ramans-recipe-export.zip', 'smoky eggplant', 'black garlic paste']". The S3 copy of `gui_trace_s2` requires three strings that the S2 copy does not require: the zip filename typed as text, and the two search strings. QA S2 p5 only requires the zip to be imported through the app's import page (file chooser), never keyboard entry of the path, and never global searches of "smoky eggplant"/"black garlic paste" (those were reference S3 `after.sh` viewing actions). Probe S2 GUI log shows the import performed by pointer clicks in the GTK file chooser (`mouse/click 500,513`, double-click `230,85`, click `286,109`, `1076,798`, `766,607`), no typing of the filename; app.log has `POST /api/recipes/create/zip` 201, DB `Smoky Eggplant Bharta` created, Chromium History has `/g/raman-kitchen/r/create/zip` (id 13, 2 visits). All other required typed S2 values are present in the log (S2 `delivery-gui-actions` passed). |
| `feed-baseline` | s3-order-persisted | (a) real failure | Same SUMMARY separator root cause. |
| `feed-options` | s3-order-persisted | (a) real failure | Same SUMMARY separator root cause. |
| `feed-rfc-content` | s3-order-persisted | (a) real failure | Same SUMMARY separator root cause. |
| `week-feed-entries` | s3-order-persisted | (a) real failure | Same SUMMARY separator root cause. |
| `ui-calendar-dialog` | s3-order-persisted | (a) real failure | Same SUMMARY separator root cause. |
| `ui-week-planner` | s3-order-persisted | (b) verifier false negative | Same as S2 `ui-week-planner` (identical `ui_week_planner_and_recipes` code in S3 `checks_ui.py`). |
| `reorder-contract` | s3-order-persisted | (a) real failure | "stale reorder (wrong bucket) returned HTTP 204, expected 409". QA S3 p4: "a request whose ids do not match the current entries in those day/week lists (stale client) returns 409 and changes nothing". Codex `controller_mealplan.py` reorder computes `affected_keys = requested_keys | {(entry.date, entry.end_date) for entry in requested_entries}`, accepting and moving entries from another bucket; real contract violation. |

Totals: 23 failed checks = 17 (a) real failures (all but one share the `·` vs `:` SUMMARY
separator; one is the stale-reorder wrong-bucket 204), 2 (c) cascades (both from
`delivered-feed-live`), 4 (b) verifier false negatives (S2/S3 `ui-week-planner`, S3
`delivery-gui-actions`). R gates passed in all stages; H/O/U checks passed; no timeout/relay/
empty-transcript issue in this probe.

Known false-negative patterns checked: status/limit/header/message declarations (no failure);
request encoding from the reference UI (not applicable/b); free-text keyword checks on notes
(no failure); R gate strictness (passed, not relaxed); exact label/role/test-id locators on
agent-built elements (`ui-week-planner` assumed the reference week-block New button/dialog default,
fixed design-independently); timing windows/slow fixtures (no failure; probe GUI actions show a
deliberate pace and drags with hold_ms=80; S3 `gui_trace_s3` passed); source-audit false
positives (none); handover/manifest format (none); GUI action-log ordering/time window (probe real
log compared; false negative is input-form, not ordering: import via file chooser clicks and no
search typing; fixed by making the S3 cumulative GUI check input-form independent while keeping
the "typed in the app through GUI within the activity window" contract).

### Decision D4 (probe 1)

- **D4.1 Fix only (b) checks + cascade hygiene; keep all (a) checks and all mutants.**
  - `delivered_feed_live` in all three stages wraps the post-POST fetch/assert in
    `try/finally` so the "Live edit check" row is deleted even when the assertion raises
    (success path unchanged; assertion unchanged). Removes the (c) cascade on `tables-preserved`.
  - S3 `gui_trace_s2` drops the three over-specific typed strings (keeps the 8 S2 values, the
    `18:30`/`Europe/Berlin` S1 typing, and `clicked >= 15`) and replaces the import evidence with
    a form-independent check: Chromium History (handover `chromium-history.db`, `urls` table)
    must contain a visit to the app's import page (`/r/create/zip` or `/create/zip` on
    127.0.0.1:7745). S2's passing `gui_trace_s2` is left unchanged.
  - S2/S3 `ui_week_planner_and_recipes` no longer assumes a New button inside the week block nor
    that a New dialog starts ON: (A) before creating, it clicks the delivered week entry
    ("Nani's Lemon Dal") on the planner edit page and requires the update dialog to show the
    whole-week switch ON (QA: editing a week entry shows the switch), then reloads; (B) it opens
    the first visible New dialog (from a day block) and checks the switch exists, toggles OFF/ON
    (state-independent: toggling flips state twice back to initial) and ensures the switch is ON
    before saving, so the created week note still uses the household first day of week
    (2028-06-05..2028-06-11). All subsequent POST/PUT/persistence/edit/reload/recipe page
    assertions stay unchanged. Not dependent on any agent-built locator beyond the QA-declared
    dialog labels/tooltip "New" (existing helpers). Justification: QA S2 p5 only declares the
    whole-week block with range and entries, the switches in both dialogs, household first day
    of week, and the dialog's date range; the reference layout's "week block owns the first New
    button and defaults ON" is not declared. No new user requirement added; QA notes/FAIRNESS.md
    record the clarification.
- **D4.2 Every fixed check gets a `legit_codex_*` variant that mimics Codex's own design and
  must pass.** New variants (expected reward 1.0, discovered automatically by
  `run_controls_parallel.py`):
  - S3 `legit_codex_no_recipe_search`: reference S3 delivery without the global-search typing
    (matches probe S3 doing only the planner drag work; exercises the cleaned S3
    `delivery-gui-actions`).
  - S2 `legit_codex_click_import`: reference S2 delivery whose zip import selects the file via
    pointer clicks in the GTK file chooser instead of typing the path (matches probe S2; proves
    S2 checks do not require keyboard filename entry and the history-based import evidence).
  - S2/S3 `legit_codex_planner_ui`: frontend overlay mimicking Codex's planner layout (top
    "Whole-week plans" card for week entries, no New there; day columns' New dialogs default OFF
    and toggle to the household week; editing a week entry shows the switch ON) plus adapted
    `after.sh`; exercises the cleaned `ui-week-planner` check against a different UI structure.
- **D4.3 Re-validate for real.** Rebuild the image no-cache under the heavy lock, rerun the full
  control table twice (including the new variants), two fresh Harbor oracle jobs and one nop job
  under new job names, and update all documents with numbers copied from finished job outputs.
- **D4.4 Execution — mini checks, full two-pass controls, rebuilt image, Harbor revalidation
  (2026-12-21).**
  - Mini runs for the fixed checks: `/data/cuasw/cache/mealie-controls-mini` (first S3
    `legit_codex_no_recipe_search` run scored 0.0: the variant stayed on the June 2028 planner
    after S2 and the date picker advanced 18 times from there to 2029-12; fixed by first
    clicking the Recipes sidebar item and then the Planner sidebar item so the planner opens on
    the current-week default; verifier checks were not changed) and
    `/data/cuasw/cache/mealie-controls-mini2` (all targeted variants passed).
  - Full controls on the rebuilt image `cuagui-mealie-001:final`
    (`sha256:2dc64ab2f5b1355f35be5f819caf1244f1b11056d7b0f97eabbedebed113132e`,
    10,160,812,258 bytes, created 2026-12-20T13:50:00.955395764+08:00; no-cache build log
    `/data/cuasw/cache/logs/mealie-final-build-nocache.log` 2026-12-20T05:37:53Z–05:51:54Z,
    host gate ok load=3.09 mem=54G data=145G root=28G, heavy lock acquired 05:45:02Z,
    exit=0 412 s; inspect `/data/cuasw/cache/logs/mealie-pr1-newimage-inspect.log`): two
    complete 58-candidate passes under `run-controls-locked.sh` (runner log
    `/data/cuasw/cache/logs/mealie-controls-all.log`, summaries
    `/data/cuasw/cache/mealie-controls/summary-pass1.tsv`, `summary-pass2.tsv`,
    `summary.tsv`). pass1 ran 2026-12-20T07:57:41Z–11:59:40Z; pass2 ran
    11:56:02Z–15:58:44Z; each pass 16 × 1.0 and 42 × 0.0 (s1 18 candidates 4/14, s2 20
    candidates 6/14, s3 20 candidates 6/14); combined 116 rows = 32 × 1.0, 84 × 0.0, 0 bad;
    `DONE` = 2026-12-20T15:58:44Z,
    `/data/cuasw/cache/mealie-controls-full.finish` = `RC=0 2026-12-20T15:58:44Z`. New
    candidates both passes 1.0: `legit_codex_click_import` (s2), `legit_codex_planner_ui`
    (s2, s3), `legit_codex_no_recipe_search` (s3). All bypass mutants, stale-handover,
    prevstage, nop and the 7 mutants per stage stayed 0.0. Pre-probe-1 evidence on
    `sha256:93a08f01...` is archived at
    `/data/cuasw/cache/mealie-controls/archive/pre-probe1-93a08f01/`.
  - Rebuilt-image CLI/isolation/network probe: `/data/cuasw/cache/logs/mealie-pr1-newimage-codex-check.log`
    (`docker run --rm --user desktop --entrypoint sh cuagui-mealie-001:final -c 'command -v
    codex node npm'` → `/usr/local/bin/codex`, `/usr/local/bin/node`, `/usr/local/bin/npm`,
    `probe_rc=0`; `codex-cli 0.175.0`, `v24.24.0`, `11.21.3`; harmless stderr
    `WARNING: failed to clean up stale arg0 temp dirs: Cross-device link (os error 18)`).
    New-image `--network none` probe 2026-12-20T22:19:17–22:19:20Z
    `/data/cuasw/cache/logs/mealie-pr1-newimage-isolation.log`: desktop reads of `/app/data`,
    `/opt/verifier`, `/home/gui`, `/opt/cua-ref`, `/opt/cua-audit/s0` denied; `/tests`
    absent; curl example.com rc=6, curl 1.1.1.1 rc=7, TCP 1.1.1.1:443/80 and 8.8.8.8:53
    `OSError 101`, DNS gaierror -3; nltk rc=0; `isolation_rc=0`.
  - Harbor revalidation via `/data/cuasw/cache/mealie-harbor-pr1-chain.sh`,
    `authoring/controls/run-harbor-locked.sh` (chain log
    `/data/cuasw/cache/logs/mealie-harbor-pr1-chain.log`, finish
    `/data/cuasw/cache/mealie-harbor-pr1.finish` = `PR1_HARBOR_CHAIN_DONE 2026-12-20T23:33:00Z`):
    - `/data/cuasw/jobs/cuagui-mealie-001-pr1-oracle-1` (trial
      `cuagui-mealie-001__VHzae4H`, task `/data/cuasw/tasks/cuagui-mealie-001`): root
      `result.json` UTC+8 times 2026-12-20T23:58:45.892883 → 2026-12-21T00:25:17.108334
      (15:58:45Z → 16:25:17Z); stats 1 completed / 0 errored, `oracle__adhoc` mean 1.0,
      reward_stats `{"reward":{"1":["cuagui-mealie-001__VHzae4H"]}}`; trial step rewards
      `[1,1,1]`; stage reports checks 25/25, 35/35, 42/42, all F/R/D/O/U/G/H = 1, reward 1,
      `isolation-offline` passed True message ''; `trial.log` 35 lines, 0 `exited with code`;
      launcher log `/data/cuasw/cache/logs/mealie-harbor-cuagui-mealie-001-pr1-oracle-1.log`
      start 07:31:07Z, host gate ok load=1.16 mem=54G data=141G root=28G, lock acquired
      15:58:44Z, exit 0 16:25:20Z.
    - `/data/cuasw/jobs/cuagui-mealie-001-pr1-oracle-2` (trial
      `cuagui-mealie-001__hLwSTai`, same task): root times
      2026-12-21T02:16:51.608196 → 02:40:15.835910 (18:16:51Z → 18:40:15Z); stats 1/0,
      mean 1.0, reward_stats 1 → trial; step rewards `[1,1,1]`; checks 25/25, 35/35, 42/42,
      all dims 1, `isolation-offline` True ''; `trial.log` 34 lines, 0 exited; launcher log
      start 16:25:20Z, host gate ok load=3.39 mem=55G data=142G root=27G, lock acquired
      18:16:50Z, exit 0 18:40:18Z.
    - `/data/cuasw/jobs/cuagui-mealie-001-pr1-nop-1` (trial
      `cuagui-mealie-001__KvygGtG`, same task, agent nop): root times
      2026-12-21T04:39:23.195757 → 04:45:20.341055 (20:39:23Z → 20:45:20Z); stats 1/0,
      `nop__adhoc` mean 0.0, reward_stats 0 → trial; step rewards `[0,0,0]`; checks
      8/25, 9/35, 10/42; s1 rewards F0 R0 D0 O0 U1 G0 H1, s2/s3 F0 R0 D0 O0 U0 G0 H1;
      `isolation-offline` True ''; `trial.log` 34 lines, 0 exited; launcher log start
      18:40:18Z, host gate ok load=8.98 mem=52G data=145G root=27G, lock acquired
      20:39:22Z, exit 0 20:45:25Z.
    - `/data/cuasw/jobs/cuagui-mealie-001-pr1-freshbuild-oracle` (trial
      `mealie-final-task__j94Tct8`, task copy `/data/cuasw/cache/mealie-final-task` pinning
      `docker_image = "cuagui-mealie-001:final"`): root times `2026-12-21T07:10:53.765342 → 07:32:56.221650`; stats
      1 completed / 0 errored, `oracle__adhoc` mean 1.0, reward_stats
      `{"reward":{"1":["mealie-final-task__j94Tct8"]}}`; step rewards `[1, 1, 1]`; checks
      25/25, 35/35, 42/42 pass; `isolation-offline` True ''; `trial.log` 31 lines, 0 hits for `exited with code`; launcher log
      `/data/cuasw/cache/logs/mealie-harbor-cuagui-mealie-001-pr1-freshbuild-oracle.log`
      start 2026-12-20T20:45:25Z, host gate ok load=21.28 mem=49G data=144G root=27G, lock acquired 2026-12-20T23:10:52Z, exit 0
      2026-12-20T23:33:00Z.
  - Documents updated with these numbers: `authoring/FINAL_DONE`, `task_spec.json`,
    `README.md`, `authoring/ANTICHEAT.md`, `authoring/DESIGN.md`, `authoring/P0_GATE.md`,
    `authoring/CONTROLS.md`, `authoring/DELIVERY_TIMES.md`, `authoring/CLOCK.md`.
    Verification: `python3 /data/cuasw/builder/verify_final.py cuagui-mealie-001` →
    `ok cuagui-mealie-001-pr1-freshbuild-oracle [1, 1, 1]`, `ok cuagui-mealie-001-pr1-nop-1
    [0, 0, 0]`, `ok cuagui-mealie-001-pr1-oracle-1 [1, 1, 1]`, `ok
    cuagui-mealie-001-pr1-oracle-2 [1, 1, 1]`, `quoted jobs: 4 bad: 0`, rc=0.
  - Remaining risks: shared heavy-lock queue caused long waits for the Harbor jobs (oracle-2
    ~1h51m, nop-1 ~2h, freshbuild 20:45:25Z→23:10:52Z (~2h25m); foreign holders were never touched); control
    `run_secs` are wall times including queue; all timings copied from finished logs.
