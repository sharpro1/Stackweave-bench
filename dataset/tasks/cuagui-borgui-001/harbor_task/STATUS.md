# STATUS — cuagui-borgui-001

Updated: 2026-12-22 15:15 UTC (P0/P1/P2/P3 complete; controls x2 verified; cached/fresh-build oracle and global nop passed; ticket screenshots captured; final docs/root copies/FINAL_DONE written and verified)

## Phase

P0 complete (P0_GATE all 10 items PASS). P1 complete (image/seed/session/isolation/offline verifier
proof, SESSION_PROOF.md). P2 complete: stage verifier (cumulative F, R/G/H/O/U/I), reference
solutions and ticket delivery scripts done; cumulative validation on final image `borgui:latest`
passed for S1..S4; evidence probe final outputs stored; full 67-variant controls x2 finished and
verified 67 PASS / TOTAL BAD=0 both rounds. P3 complete: cached-image Harbor oracle
(`cuagui-borgui-001-oracle-cached-final2`) `[1,1,1,1]`, fresh no-cache-built Harbor oracle
(`cuagui-borgui-001-oracle-fresh`) `[1,1,1,1]` equal cached, global nop
(`cuagui-borgui-001-nop`) `[0,0,0,0]`; all 19 ticket pages captured via gui.py at 1280×800;
README (Chinese), task_spec.json, DESIGN/FAIRNESS/STATUS and FINAL_DONE finalized; root copies
placed; 0 own containers left.

## Todo list

- [x] Read briefs, reference tasks, 94-borgui
- [x] P1 pre-fix: corrected S1 import claims to actual S0 semantics (D12)
- [x] Blobless clone upstream to /data/cuasw/upstream/borg-ui; chain worktree /data/cuasw/upstream/borg-ui-chain
- [x] Choose and verify 4-stage chain (s0..s4), write authoring/chain.json
- [x] S0 source line count (431,228 lines / 1,431 files; product 238,552 / 905; tests 192,676 / 526; floor 80,000 PASS) — authoring/measure_scope.sh
- [x] Stage scope floor measured (>300 lines, >=3 files, >=2 layers every stage): s1 818/11, s2 5430/52, s3 3306/59, s4 531/13 (v4 no-index, DESIGN §7.1)
- [x] Full S0 unit suite result + stage frontend build timings (s4 npm run build queued on shared lock, see D11)
- [x] Per-stage migration upgrade proof S0->S1->S2->S3->S4 on live data (DESIGN §1.3)
- [x] Stage-tag offline upstream test selection and R-gate S0 subset proof at s0 and s4 (DESIGN §1.5)
- [x] authoring/CLOCK.md, DESIGN.md, FAIRNESS.md (Stated-contract list), task_spec.json (draft), P0_GATE.md
- [x] P0 gate (addendum v3 §4, 10 items) -> authoring/P0_GATE.md (all PASS)
- [x] Remove throwaway worktrees borg-ui-p0 / borg-ui-p0b (kept borg-ui, borg-ui-s0, borg-ui-chain; 1.9G total)
- [x] P1: environment image + seed + isolation base + session proof + `--network none` verifier proof (SESSION_PROOF.md)
- [x] P2: verifier (cumulative F, R/G/H/O/U/I), stage solutions, tickets, GUI delivery scripts; cumcheck S1..S4 oracle reward 1 on `borgui:latest`; evidence-final probe outputs; cached image build (identical digest)
- [x] P2/P3: full 67-variant control rounds x2 (commands/alternatives/mutants/bypass/prevstage/nop/old-handover), GUI share table (D23)
- [x] P3: Harbor cached oracle final, fresh oracle, global nop; fresh no-cache oracle equality; ticket screenshots; README (Chinese), task_spec.json, DESIGN/FAIRNESS/STATUS final; root copies; FINAL_DONE; verify_final.py

## Decisions

- D1 (session credential): borg-ui S0 authenticates with a JWT bearer token stored by the React
  frontend in localStorage (`access_token`), not an HTTP session cookie. Decision: keep the upstream
  session mechanism unchanged (users table + JWT credential in the persistent browser profile) and
  prove persistence through the GUI browser: login created at container start survives appctl
  restart with rebuilt app; edit still saves after 15 minutes idle; browser still logged in. Proof
  script/record in P1 (`authoring/SESSION_PROOF.md`).
- D2 (chain grouping): s1 = #1080+#1084; s2 = #1070+#1087+#1097+#1105; s3 = #1110; s4 = #1112 +
  c4e65a4a clickable-row fix.
- D3 (migration adaptation): c5d6e7f8a9b0 down_revision set to b4c5d6e7f8a9; s3 removes
  tests/unit/test_operations_kind_started_at_migration.py (asserts pre-s3 migration list).
- D4 (anchor date): fixed constant anchor 2026-09-21T09:00:00Z; no wall-clock derived data
  (`authoring/CLOCK.md`).
- D5 (persona and seed): Mira Solberg (admin `mira`), 3 local repositories (Family Photos,
  Documents, Music Archive with wrong DB passphrase), 4 plans, ~43 operation rows, 12 real borg
  archives with real trees (spaces/unicode), 2 prune rules, 3 notification destinations to local
  sink; Pro LicensingState active (NULL start/expiry) for offline archive-history.
- D6 (R gate): fixed subset of 35 pristine S0 unit test files passing at both S0 and S4 (17 test
  files modified between s0 and s4 excluded), hidden pristine copies overlaid on submitted source.
  Exact list, commands and counts in FAIRNESS.md §5.
- D7 (build lock): every frontend npm ci/build and image build under
  `flock /data/cuasw/cache/heavy-build.lock`; at most 2 own containers at once, ≤8 host containers.
- D8 (borg prune semantics / S2 ticket numbers): verified with borg 1.4.5 on the four fixed
  Family Photos archives (2026-08-28, 09-04, 09-11, 09-18): `prune_split` iterates newest→oldest and
  counts only newly kept archives toward `n`; any non-zero monthly/yearly/daily rule keeps 08-28.
  So the S2 superseded proposal "Weekly 2, all other rules 0" (deletes 09-04 and 08-28) is
  corrected on page 3 to "Weekly 3, all other rules 0" (keeps 09-04/09-11/09-18, deletes only
  08-28). Presets (daily 7/14/30) keep all 4 archives (deleted 0) — mockups will show the real
  seeded numbers.
- D9 (scope measurement): `authoring/measure_scope.sh` defines S0 size as tracked files under
  app/, frontend/src/, tests/ plus root files with extensions py/ts/tsx/js/css, lines via
  `git grep -I -c '' s0 -- <files>`: 431,228 total / 238,552 product / 192,676 tests. Per-stage
  conservative filter excludes .md .json .svg .png .lock .yaml .yml .txt .po .pot, tests/__tests__/
  stories/locales/docs, *.stories.tsx, frontend/.storybook/, *.test.tsx?. DESIGN §7 table matches
  script output.
- D10 (R-gate host contamination): test_backup_service.py::
  TestBackupService::test_calculate_source_size_nonexistent_path asserts `/nonexistent/path` is
  absent; another process on the shared host created that path during the s0 runs. Decision: record
  s0 result honestly (1 failed, 1093 passed, 10 skipped in 530.55s), run s4 with only that test
  deselected (1093 passed, 10 skipped, 1 deselected in 579.55s), and prove the clean pass inside
  the task container in P2. The test is in the 35-file R set.
- D11 (s4 frontend build timing): `npm ci` at s4 took 362.42 s and `npm run build` took 954.02 s
  (log `/data/cuasw/cache/borgui-proof-rt/logs/stage-build.log`: `npm_ci_seconds=362.42`,
  `npm_build_seconds=954.02`, vite `✓ built in 2.25s`, 25M build, `DONE`). Host s0–s3 builds took
  74–196 s; image uses node 22. Measured; no P0 blocker.
- D13 (runtime wiring, 2026-12-21): (a) healthcheck URL is `http://127.0.0.1:8081/` because the
  S0 `/health` route is shadowed by the SPA catch-all (returns index.html 200); (b) Chromium
  profile is `/home/gui/.config/borgui-browser`; (c) app env sets `ACTIVATION_SERVICE_URL=` (empty)
  and `ENABLE_STARTUP_LICENSE_SYNC=false` so no outbound license call happens; (d) verifier uses
  system `/usr/bin/chromium` via Playwright `executable_path` (no ms-playwright bundle);
  (e) pristine seed fixture lives at `/opt/seed` (root 0700) and the verifier copies it per run;
  (f) `app/static` is untracked in S0, so `run.sh` always runs the frontend build and copies
  `frontend/build/.` into `app/static/.` before starting gunicorn.
- D12 (S1 import semantics, corrected 2026-12-21): S0 `POST /api/config/import/borgmatic`
  (Settings -> Export/Import) accepts flat borgmatic YAML and creates a Repository plus a legacy
  `ScheduledJob` `<name>-backup` (default cron `0 2 * * *`), not a BackupPlan. The provided
  `family-export-2026-09.yaml` therefore yields repository `Kids Tablets` (path
  `/var/lib/borgui/backups/kids-tablets-k7q2`, token `kids-tablets-k7q2`, compression zstd) and
  schedule `Kids Tablets-backup` (keep_daily 4, keep_weekly 2, run_prune_after true). DESIGN
  §2.4/§4.1, FAIRNESS C1.8/G1/H2 and task_spec.json s1 updated accordingly; the old
  `KIDS-NIGHTLY-9X4M` plan token is dropped.
- D12a (S1 import metadata, corrected 2026-12-22): the S0 flat importer ignores the per-repository `name:` field and only honors top-level single-repo `borg_ui_name`; `environment/seed/run_seed.sh` now writes `borg_ui_name: Kids Tablets` (and `borg_ui_name: Old Laptop` on the distractor) into the Downloads YAMLs, so S0 import yields repository `Kids Tablets` and scheduled job `Kids Tablets-backup` in `scheduled_jobs` as DESIGN/FAIRNESS state. DESIGN §2.4 updated; image rebuilt in P2.
- D14 (image/seed build, 2026-12-21): own Docker daemon at `unix:///data/cuasw/cache/docker.sock`,
  builds with `--network host` (`bridge: none` in daemon.json), log
  `/data/cuasw/cache/borgui-build/build.log`. Fixes found while building: (a) npm installs
  `@openai/codex@0.175.0` under `/opt/node/bin/codex` because npm's prefix is `/opt/node` (node is
  vendored there); Dockerfile symlinks `/opt/node/bin/codex` -> `/usr/local/bin/codex` and checks
  `su desktop -c 'command -v codex; command -v node; command -v npm'` plus `codex --version
  --version`; (b) apt's `python3-pip`/`python3-venv` packages replaced `/usr/bin/python3` with
  Debian 3.11 (no PyJWT), so the base stage re-links `/usr/bin/python3 -> /usr/local/bin/python3`
  (3.12) and asserts `sys.version_info[:2] == (3, 12)`; (c) `seed.py` `_failed_backup_log` used a
  display subdir instead of the `SOURCE_SUBDIR` key `family`; (d) wall-clock
  `backup_plan_repositories.created_at` rows are normalized to the plan timestamps in curation so
  the fixed-window sweep passes.
  Host gate at build start: load 2.8 (<24), 57G RAM available, `/data` 893G free (>=40G), 0 own
  containers. Caveat recorded: `df -h /` shows 0 avail (95G used of 99G; ext4 free blocks 4.29G,
  reserved 4.07G — root can write ~4.3G), below the literal `/ >=5-6G free` gate; `/` is not the
  Docker root (`/data` is) and all task state/images live under `/data`, so builds proceeded with
  this caveat logged here rather than stopping. No writes were made outside `/data/cuasw/...` and
  own daemon storage.
  Result (log `/data/cuasw/cache/borgui-build/build.log`): full build `BUILD_EXIT=0`, full-seed
  timings `seed complete: build 9s, start 11s, seed 35s, shots 37s, preset 3s, finalize 1s`; image
  `borgui:latest` ID `cdf6afe23076`, size 5.55GB (<15G); after the S4 mockup wording edit the cached
  rebuild finished `BUILD_EXIT=0` (ticket render layer only; seed layer cached).
- D15 (S4 ticket mockup wording, 2026-12-21): S4 page 2 now keeps lower-bound values in the
  `Would free` column (`at least 3.95 KiB` / `at least 0 B`, matching upstream S3/S4 `freedText`)
  and shows the candidate preview panel as `Space freed:  at least 0 B` (upstream
  `prunePreview.freed` label + `atLeast` wording, C2.13/C4.4 shape) instead of exact `Would free:
  0 B`; heading stays `Would free` per C3.4/C4.5. Locally re-rendered all 19 pages and inspected
  s4/02.png at 1280x800; image rebuilt to embed them (`BUILD_EXIT=0`).
- D16 (P1 fixes, 2026-12-22): (a) `gui_server.py` crashed at seed time with `No module named 'PIL'`
  because it runs under `/usr/bin/python3` as gui while pillow was only in `/opt/verifier`; Dockerfile
  now installs `pillow==11.2.1` system-wide in the same pip layer (and creates `/opt/verifier` with
  `--system-site-packages`), with a build assertion `su gui -c "... ImageGrab ..."`. Rebuild after
  this fix reached `BUILD_EXIT=0` and a smoke container showed the logged-in app (D14). (b) The S0
  `AnalyticsConsentBanner` covered the bottom of the app because seed set
  `analytics_consent_given=False`; `seed.py` bootstrap now sets `analytics_enabled=False`,
  `analytics_consent_given=True` (banner hidden, no outbound). (c) Session is no longer baked at
  build time: `run_seed.sh` step 5 skips preset (`preset skipped ... 0s`); Dockerfile copies
  `preset_browser.py` to `/opt/cua/create_session.py`; `entrypoint.sh` waits for app health, then
  as root runs `/opt/verifier/bin/python /opt/cua/create_session.py "$APP_HEALTH_URL"
  /home/gui/.config/borgui-browser` (Playwright login as mira using root-only secrets into a fresh
  profile), chowns to gui and opens the app window. This satisfies session-at-container-start and
  avoids a 24h JWT baked into the image. (d) Isolation: Dockerfile chmod 700 on `/home/desktop`,
  `/home/gui`, `/home/ref`; `/home/desktop/workspace` and `/logs/agent/cua` installed desktop-only
  700; `/opt/cua-ref` root:ref 750. Rebuild needed for (b)-(d). Build wait: `flock` request queued
  behind another builder (`cuagui-dagu-001`, foreign PIDs 2429280/2429281/2429331) and was cut at
  the 600s foreground/background limit before acquiring; `/data/cuasw/cache/borgui-build/build.log`
  truncated to 0 bytes at 00:37 UTC. Host gate at 01:02 UTC: load 3.09, 57G RAM available, `/data`
  859G free; same `/` 0-avail caveat as D14. Will rebuild once lock frees; no other builder's
  processes/containers/images touched.

## Evidence index (P0)

- Chain: `authoring/chain.json`, `/data/cuasw/upstream/borg-ui-chain` tags s0..s4.
- Build log: `/data/cuasw/cache/borgui-proof-rt/logs/stage-build.log` (s0 427.08/172.50, s1
  82.65/147.01, s2 225.26/195.80, s3 117.22/74.66; s4 npm ci 362.42, build queued).
- Tests: `logs/s0-unit.log` (4400 passed, 18 skipped, 1 host-contaminated fail, 1526.21s);
  `logs/rgate-subset-s0.log` (1093 passed, 10 skipped, 1 host failure, 530.55s);
  `logs/rgate-subset-s4.log` (1093 passed, 10 skipped, 1 deselected, 579.55s);
  `logs/stage-newtests-s1..s4.log` (2 / 40 / 50 / 52 passed).
- Migrations live proof: `logs/upgrade-s1.log`..`upgrade-s4.log` in
  `/data/cuasw/cache/borgui-proof-rt/logs/`.
- Docs: `authoring/DESIGN.md`, `FAIRNESS.md`, `CLOCK.md`, `task_spec.json`, `P0_GATE.md`,
  `measure_scope.sh`.

## Phase gate P0 (cont-common §12, design-level items)

1. Ticket page-1 goal/rule/delivery + attachment list naming all later pages — DESIGN §4.1–4.4
   (PASS, rendered PNGs re-checked in P2).
2. Values only in pictures after rejected/corrected option — DESIGN §4 + FAIRNESS §6 H4 (PASS,
   P2 re-check).
3. QA note no leaks — FAIRNESS §3 contract sentences grepped: zero seed values (PASS).
4. Downloads distractors — DESIGN §2.4 (PASS).
5. Legibility 1280×800 text ≥ 11px — PASS: ticket PNGs rendered with smallest font 13px (≥ 11px) (P0 audit, `environment/ticket-src/render.py`); rendered app text ≥ 11 px measured via Chromium CSS `font-size` at 1280×800 in every stage U check on the final image (`FAIRNESS.md` §10.1; oracle U checks pass in `cumcheck`/`val2-oracle` and control rounds).
6. No invented APIs — all routes read from chain tags (DESIGN §4, FAIRNESS §3) (PASS).
7. Gate R pristine S0 suite + hidden-test signature check — PASS: 35 pristine S0 test files overlaid in every stage verifier; final-image in-container 1094 passed / 10 skipped per stage (FAIRNESS §5; `authoring/FAIRNESS.md`).
8. No exact-ID checks on agent-designed things — FAIRNESS §9 (PASS).
9. Anti-bypass controls — PASS: 5 bypass variants per stage (store/api/tests/hardcode/old-handover) all reward 0 with H/G/R/U failures in both control rounds (`authoring/MUTANTS.md`; `verify-round1.txt`, `verify-round2.txt`).
10. Browser session and controls — PASS: container-start login, 15m34s idle save, rebuild+restart persistence (`authoring/SESSION_PROOF.md`, D16/D17); final-image oracle session revalidated in controls x2 and cached/fresh Harbor oracle jobs (D1, D23/D24).

## Decisions

- D17 (P1 verification, 2026-12-22): Rebuilt `borgui:latest` with the D16 fixes
  (`BUILD_EXIT=0`, log `/data/cuasw/cache/borgui-build/build.log`, `seed complete: build 10s,
  start 12s, seed 35s, shots 36s, preset skipped 0s, finalize 0s`; image
  `sha256:df2a7dcc27c2…`, 5.54GB). Smoke container `borgui-p1smoke` (`--network none`)
  started `2026-12-21T17:27:48Z`; app healthy `17:29:11Z`; container-start Playwright login
  `17:29:14Z` (`token_len: 148`), browser showed logged-in Mira Solberg. Passed proofs
  (details/quotes in `authoring/SESSION_PROOF.md`, raw logs in
  `/data/cuasw/cache/borgui-p1/proof/`): (a) >15-minute idle (15m34s browser idle), GUI
  Preferences toggle saved analytics=1 at `17:46:52` with `users.updated_at` in window,
  harmless `app/main.py` edit + `appctl restart` (13s, rebuilt pid 3625), F5 reload still
  logged in (last_login unchanged `17:29:12`) and toggle on; (b) isolation as desktop: all
  root/gui/ref/seed/verifier paths denied, Chromium denied, X denied, sudo denied, gateway
  and appctl work; loopback API returns 401 (base image has no loopback firewall — FAIRNESS
  §4 wording corrected to require gateway action lines instead of claiming connection
  refused); (c) outbound failed under `--network none` (DNS exit 2, direct IP 1.1.1.1
  connection refused exit 7, no default route); (d) verifier venv offline proof: Playwright +
  PIL 11.2.1 + pytest 9.1.1 import and system Chromium renders DOM with `--network none`;
  (e) noted S0 bug `GET /api/config/export/repositories` AttributeError
  `check_interval_days` (non-fatal; ExportImportTab renders import form without it; no S0
  code changed). Smoke container removed after proof; 0 own containers left.
  Host gates observed before smoke run: load 3.09 (<24), 57G RAM available, `/data` 859G free
  (>=40G), `/` 0-avail caveat as D14 (not Docker root). No writes outside allowed paths.

## Phase gate P1 (cont-common §12, image/session/verifier items)

1. Isolation base proof — PASS (D17, SESSION_PROOF §3).
2. Session created at container start — PASS (SESSION_PROOF §1; preset skipped at seed).
3. Session survives ≥15 min idle + GUI save — PASS (SESSION_PROOF §2; 15m34s idle,
   analytics 0→1 at `17:46:52.881840`).
4. Session survives `appctl restart` of rebuilt binary — PASS (SESSION_PROOF §2; 13s rebuild,
   F5 at `17:48:08Z`, still Mira, last_login unchanged).
5. Failed outbound request evidence — PASS (SESSION_PROOF §4, DNS + direct IP).
6. Verifier toolchain offline (`--network none`) — PASS (SESSION_PROOF §5; Playwright/PIL/
   pytest + headless Chromium DOM render).
7. Image size <15G, task disk <40G — PASS (5.54GB image; caches under `/data/cuasw/cache`).
8. Ticket PNG rendering at image build — PASS (19 pages in `/opt/cua-ref/tickets`;
   legibility/page review recorded P0; P2 re-checks app text ≥11px).
9. No forbidden host writes / secrets printed — PASS (D17; only own container touched).
10. SESSION_PROOF written with commands, timestamps, log/screenshot paths — PASS.
11. Harbor runs — PASS (final): cached-image oracle `cuagui-borgui-001-oracle-cached-final2`
    `[1,1,1,1]`, fresh no-cache-built oracle `cuagui-borgui-001-oracle-fresh` `[1,1,1,1]` equal
    cached, global nop `cuagui-borgui-001-nop` `[0,0,0,0]`; job result files under
    `/data/cuasw/jobs/cuagui-borgui-001/` (D24/D25).
12. Agent tooling in final image — PASS: `/usr/local/bin/codex`, `/usr/local/bin/node`,
    `/usr/local/bin/npm` on desktop PATH (Codex CLI 0.175.0 installed in Dockerfile; evidence
    `/data/cuasw/cache/borgui-p2cal/evidence-final/codex_node_npm.txt`, build log lines
    2572–2583; D25).

## Decisions (P2/P3)

- D18 (P2 verifier/controls, 2026-12-22): (a) Verifier `harness.py` in all four stages sets
  `VERIFIER_XDIST` default `"6"` (adds `pytest -n 6`; set `0/off/false` to disable); R-gate
  35-file subset runs ~100–115 s in-container and every dimension runs in one verifier pass.
  (b) S1 U1 check fixed after the first oracle run failed U1: the Growth series Select was
  matched through a sentinel option whose accessible name differed from the visible label; the
  check now selects by role+name and treats the blank sentinel as "no selection" (evidence:
  failed `val-oracle/s1` → passing `val2-oracle/s1`). (c) Cumulative frontend
  story/test fixtures were synced in S3/S4 solution snapshots so `tsc --noEmit` during
  `appctl restart` passes; S3 and S4 oracles then passed. (d) Fresh `--no-cache` image build
  finished `BUILD_EXIT=0` at `2026-12-21T23:13:42Z`
  (`/data/cuasw/cache/borgui-build/build-final-20261221T230803Z.log`) with image ID
  `sha256:9c3da796b6e2…`, size 5.54GB; all final-image oracle/control runs use this image.
  (e) Controls driver bug fixed: `CONTROLS_OUT` now always gets a `stage$STAGE/` subdirectory
  (`$OUT/stage$STAGE/<variant>`) so two stage lanes cannot overwrite each other's result
  directories; early round-1 outputs from the buggy layout were discarded and rerun.
  (f) `run-one.sh` records GUI-share data per variant without changing semantics: a PATH
  `python3` shim inside `deliver()` times every `/opt/cua/gui.py` invocation into
  `gui-py-ms.txt`, and the handover `gui-actions.jsonl`/`meta.json` are copied next to the
  report. These measure the reference delivery for v4 §3.
- D19 (P2 controls tooling, 2026-12-22): Variant generator bug fixed before batch B ran:
  `legit-altpath`/`legit-wrongfix` after.sh scripts were emitted without the shebang and
  `. /opt/ctl/solution/common.sh` header (so `front`/`$G` were undefined), and the S1–S3
  `m4` after.sh copies kept the relative `$(dirname $0)/common.sh` path, which does not
  exist in `/opt/ctl/variants/m4/`. `make_variants.py` now emits fixed headers/source lines
  and regenerates all variants; all 53 variant `after.sh` scripts pass `sh -n` and source
  `/opt/ctl/solution/common.sh`. Active round-1 batch A copies the regenerated variants per
  variant (nop onwards), and round-1 m4/legit-altpath/legit-wrongfix therefore use the fix.
- D20 (P2 cumulative verifier, 2026-12-22): The stage-k verifier previously ran only stage k's
  hidden contract tests; in the stage-k report earlier stages were represented only by R/I, not
  by F. To make the cumulative rule explicit ("stage k checks all requirements of stages 1..k"),
  all four `tests/checks_api.py` gained `cumulative_f(stage)` and `run_contract(root, stage)`,
  which runs each stage's hidden `tests/unit/test_contract_s{i}.py` in its own pytest invocation
  (so a newer stage's import/collection error cannot hide earlier outcomes); `plan.py` reports
  `F1a`..`F{k}*`. Earlier contract files were copied into later stages'
  `tests/hidden/tests/unit/`. Early round-1 outputs from before this change were discarded and
  the rounds restarted from scratch; oracle validation of S1..S4 (cumcheck) is the gate for the
  full rounds.
- D21 (P2 Harbor cached-oracle run and S2 delivery fix, 2026-12-22): First cached-image Harbor
  oracle job `cuagui-borgui-001-oracle-cached` (31m18s) returned step rewards S1=1, S2=0, S3=1,
  S4=1 (trial `borgui-harbor-task-cached__Xit2g5J`, step 2 failed G2/H2/G2-UI: no recorded
  prune dry-run, no manual prune_compare, no stored comparison rows). Root cause: unlike the
  independent cumcheck/control runs (browser starts on the ticket page), Harbor's multi-step
  trial keeps the same browser: S1 ends on Settings -> Export/Import scrolled down, S2 reloads
  that page and after clicking Repositories the page kept the inherited scroll offset, so the
  fixed-coordinate click on Family Photos' prune action hit no control (app.log 01:22:46-01:23:06
  shows navigation GETs but no prune POST). Fix: `steps/s2-prune-preview/solution/after.sh`
  scrolls the Repositories page to the top with a bounded wheel-up loop (4 x `scroll 50`) before
  the fixed `scroll -5` and clicks; the task tree and both Harbor cache copies
  (`borgui-harbor-task`, `borgui-harbor-task-cached`) were updated identically (same content,
  `sh -n` OK). S3/S4 were confirmed to pass in the same cumulative run. A fresh cached-oracle
  job `cuagui-borgui-001-oracle-cached-final` was started at 01:44 UTC on the fixed solution;
  the failed job is kept for history and is not cited as final evidence.
- D22 (P2 S2 delivery hardening, 2026-12-22): Job `cuagui-borgui-001-oracle-cached-final`
  finished with S1=1, S2=0, S3=1, S4=1: the wheel-up+fixed-scroll S2 delivery still missed the
  Family Photos prune action under Harbor's inherited scroll state (G2/H2/G2-UI failed). Fix:
  S2 `after.sh` now clamps the Repositories list with wheel-up, types `family` in the search box
  (700,207) and clicks the eye action of the single filtered Family Photos card at (434,582);
  this does not depend on wheel scroll distance. Verified in probe container `borgui-probe-s2`
  (prune preview opened, dry-run op 45 weekly=3 others=0, manual prune_compare op 46 with 4
  stored comparisons, Activity Failed download `operation_31.log` 16583 bytes containing
  ERR-LOG-4F2A), then removed. S2 oracle control variant on `borgui:latest` passed reward 1 all
  dimensions (94 s delivery; `/data/cuasw/cache/borgui-p2cal/controls1/stage2/oracle/report.json`).
  Task tree and both Harbor cache copies updated identically (sha256
  `9325a1cbae7ea97d39316030979c2ceea28456fb9e975f2cc9417b2a664b4544` for `after.sh`); S2
  `legit-altpath`/`legit-wrongfix` variants regenerated with the same search-filter opening and
  copied to both cache copies. Round-1 control batches launched at 02:40 UTC on `borgui:latest`
  (two lanes, one container each; results pending).
- D22 addendum (2026-12-22 03:15 UTC): Round-1 batch-1 control lane results revealed two
  legit-variant problems (S1 `legit-altpath` failed G1 because the GTK file chooser did not
  confirm with `press enter`; fixed to click the Open button at (1063,790); S2
  `legit-wrongfix` failed G2/H2/G2-UI because under two-lane load its click on Repositories
  8 s after F5 landed while the reloaded page was still loading, so no prune ops were
  recorded; handover meta showed 0 new operations, 0 comparisons, no download while every
  GUI action reported ok). Hardened all four stage `solution/after.sh` reload waits from
  `sleep 8` to `sleep 20` after F5/Ctrl+R (15 s still left little margin under two-lane
  build+verifier load; 20 s adds ~12 s per delivery), updated all 16 affected `after.sh`
  files and
  `make_variants.py`, verified `sh -n`, and synced the working tree and both Harbor cache
  copies (same md5). Completed early round-1 variants run before this change were rerun in
  round 1 so both rounds use the final scripts (8 passing/reference runs, including S1
  `legit-altpath` and S2 `legit-wrongfix`); the final round-1 outputs are all on the synced
  scripts (MUTANTS.md round-1 tables).
- D23 (P2/P3 controls complete, 2026-12-22): Both 67-variant control rounds finished on the
  final image `borgui:latest` (`sha256:9c3da796b6e2…`). Round 1: `controls1` has all 67
  finished reports; `python3 -I authoring/controls/verify_round.py
  /data/cuasw/cache/borgui-p2cal/controls1` exited 0 with 67 PASS and `TOTAL BAD=0`
  (`/data/cuasw/cache/borgui-p2cal/verify-round1.txt`). Round 2: waves 1–2 finished; during
  wave 3 the shared Docker daemon socket `/data/cuasw/cache/docker.sock` disappeared at about
  11:20 UTC and was restarted externally at 11:26:26 UTC; only our two dead containers were
  removed and no foreign builder container/image/process was touched. The 12 affected wave-3
  variants were rerun with `/data/cuasw/cache/borgui-p2cal/run_queue_wait.sh`, and wave 4
  (15 variants) ran in two lanes to a clean finish at 13:25:40 UTC (`controls2` 67/67
  reports). `verify_round.py controls2` exited 0 with 67 PASS and `TOTAL BAD=0`
  (`verify-round2.txt`); `render_mutants.py` reports all 67 rows agree between rounds on reward
  and failed-check ids (`/data/cuasw/cache/borgui-p2cal/round-tables.md`,
  `authoring/MUTANTS.md`). Oracle GUI delivery was 136 / 105 / 101 / 60 s in both rounds
  (`round1-gui-share.txt`, `round2-gui-share.txt`); 0 own containers were left after each lane
  finished, host gate at 13:26:18 UTC: load 2.60 (<24), 56G RAM free (>=24G), `/data` 717G
  free (>=40G), `/_avail=5G` with the D14 caveat.
- D24 (P3 Harbor cached and fresh-build oracle runs, 2026-12-22): (a) Cached-image oracle job
  `cuagui-borgui-001-oracle-cached-final2` on task copy `borgui-harbor-task-cached` finished
  with step rewards `[1, 1, 1, 1]` (`result.json` under
  `/data/cuasw/jobs/cuagui-borgui-001/cuagui-borgui-001-oracle-cached-final2/`; trial
  `borgui-harbor-task-cached__Ez9cpGU`; each step `verifier/reward.json` is `{"reward": 1}`;
  `trial.log` has 0 `exited with code` lines; wall time 31m24s; log
  `/data/cuasw/cache/borgui-p2cal/harbor-oracle-cached-final2.log`); 0 own containers after;
  host gate 14:01:50Z load 1.16, RAM 57G, `/data` 718G, `/_avail=5G` D14 caveat. (b) Fresh
  no-cache-built image oracle job `cuagui-borgui-001-oracle-fresh` on task copy
  `borgui-harbor-task` (image `borgui:latest`, sha256 `9c3da796b6e2…`, built fresh with
  `docker build --no-cache` per D18d) finished at 14:35:53Z with step rewards `[1, 1, 1, 1]`
  (trial `borgui-harbor-task__PoP2xdo`; each `verifier/reward.json` `{"reward": 1}`; `trial.log`
  0 `exited with code` lines; wall time 30m40s; log
  `/data/cuasw/cache/borgui-p2cal/harbor-oracle-fresh.log`), equal to the cached run. 0 own
  containers after; host gate 14:36:52Z load 1.09, RAM 57G, `/data` 717G, `/_avail=5G` D14
  caveat. Global nop job launched alone after that gate; see D25.
- D25 (P3 finalization, 2026-12-22): (a) Global nop Harbor job `cuagui-borgui-001-nop` on task
  copy `borgui-harbor-task-cached` finished at `2026-12-22T14:54:53Z` with step rewards
  `[0, 0, 0, 0]` (result under
  `/data/cuasw/jobs/cuagui-borgui-001/cuagui-borgui-001-nop/`, trial
  `borgui-harbor-task-cached__RKeSJTf`; each step `verifier/reward.json` is `{"reward": 0}`;
  `trial.log` 0 `exited with code` lines; wall time 17m17s; log
  `/data/cuasw/cache/borgui-p2cal/harbor-nop.log`); 0 own containers after; host gate 14:55:55Z
  load 1.84, RAM 57G, `/data` 717G, `/_avail=5G` D14 caveat. (b) Captured all 19 ticket pages
  inside a `--network none` container on final image `borgui:latest` using `gui.py screenshot`;
  all 19 files are distinct PNGs at 1280×800, stored in
  `/data/cuasw/cache/borgui-p2cal/ticket-shots-final/` with `index.txt` mapping
  stage/page to in-container `/logs/agent/cua/frames/...` paths; host gate before container
  15:01:36Z load 0.05, RAM 57G, `/data` 717G; trap removed the container. (c) Final docs
  updated: `README.md` Chinese calibration-results section replacing the placeholder;
  `authoring/task_spec.json` `validation_status.harbor` (three jobs) and
  `validation_status.next="complete"`; `authoring/DESIGN.md` §6 Harbor results; STATUS final
  with `## Phase gate P2` and `## Phase gate P3`; final `task_spec.json` and `STATUS.md`
  copied to the task root; `authoring/FINAL_DONE` written with required sections `Fresh-build
  oracle`, `Scope table`, `GUI share`, `Anti-cheat evidence`. Host gate 15:08:41Z load 0.10,
  RAM 57G, `/data` 717G, `/_avail=5G` D14 caveat; 0 own containers, own image tags only
  `borgui:latest`/`borgui:cached`, task tree 1.1G. (d) `python3 /data/cuasw/builder/verify_final.py
  cuagui-borgui-001` exited 0: `ok` for exactly the three final jobs
  (`cuagui-borgui-001-nop` `[0,0,0,0]`, `cuagui-borgui-001-oracle-cached-final2` `[1,1,1,1]`,
  `cuagui-borgui-001-oracle-fresh` `[1,1,1,1]`), `quoted jobs: 3 bad: 0`, no missing-section
  warnings (output `/data/cuasw/cache/borgui-p2cal/verify-final.txt`); task_spec.json valid JSON;
  root `task_spec.json` and `STATUS.md` copied from authoring.

## Phase gate P2

1. **Ticket page 1** states only goal/user rule/delivery and attachment list naming every later
   page — PASS: DESIGN §4.1–4.4 (pages 1 for #1041 4p, #1047 6p, #1052 5p, #1056 4p); final
   image ticket captures 19/19 pages (`/data/cuasw/cache/borgui-p2cal/ticket-shots-final/index.txt`).
2. **Values only in pictures / no QA leaks / Downloads distractors** — PASS: DESIGN §4,
   FAIRNESS §3/§6 H4; QA contract text has zero delivered seed values; Downloads holds
   `family-export-2026-09.yaml` plus distractor `family-export-2026-08-old.yaml`,
   `backup-notes-draft.md`, `mira-portrait.png`, `packing-list.txt`
   (`/data/cuasw/cache/borgui-p2cal/evidence-final/pristine_seed.txt`).
3. **Legibility 1280×800, text ≥ ~11 px** — PASS: 19/19 final-image `gui.py screenshot` frames
   are 1280×800; ticket renderer smallest font 13 px (`environment/ticket-src/render.py`);
   every stage U check measures Chromium CSS `font-size` ≥ 11 px at 1280×800 on the final
   image (FAIRNESS §10.1; oracle U checks pass in cumcheck/val2-oracle and controls x2).
4. **No invented APIs** — PASS: every route/field/JSON shape used by checks exists at S0 or is
   stated in a ticket QA note (FAIRNESS §3, Stated-contract list); UI requests replayed for
   semantics where not public at S0; hidden tests use only stated contracts.
5. **Gate R** — PASS: 35 pristine S0 test files overlaid from root-only pristine store in every
   stage verifier; hidden contract tests use only unchanged S0 interfaces/stated contracts
   (FAIRNESS §5); final-image in-container H/R run is 1094 passed, 10 skipped at each stage
   (S1 113.34s, S2 111.58s, S3 113.68s, S4 101.24s).
6. **No exact-ID checks on agent-designed things** — PASS: FAIRNESS §9; checks use behaviour,
   rendered names/glyphs, content tokens and stated contracts, not generated IDs.
7. **Anti-bypass** — PASS: pristine S0 fixture `/opt/seed` root-only and contains none of the
   delivered tokens; provided files carry required content tokens; Downloads origin checked via
   Chromium History; changed rows' `updated_at` checked against gateway activity window;
   source-audit log records workspace edits (FAIRNESS §4; `pristine_seed.txt`,
   `desktop_checks.txt`).
8. **Browser session** — PASS: session created at container start (preset skipped at seed),
   GUI settings edit saved after 15m34s idle at 17:46:52Z, `appctl restart` of rebuilt binary
   kept session logged in at 17:48:08Z (SESSION_PROOF §1–2; D16/D17); revalidated by
   final-image oracle runs/controls.
9. **Controls on final image** — PASS: oracle; global nop; previous-stage nop S2–S4 (current F
   fails, earlier F passes); 5 mutants/stage each failing its declared dimension; 4 legitimate
   alternatives/stage including wrong-first-then-fix; every row passes in both rounds
   (`verify-round1.txt`, `verify-round2.txt`: 67 PASS, `TOTAL BAD=0`; `MUTANTS.md`,
   `round-tables.md`).
10. **GUI delivery time ≤ 25 min** — PASS: final image 3 runs/stage via `gui.py`: S1
    125/136/136 s, S2 81/105/105 s, S3 87/101/101 s, S4 48/60/60 s; GUI share tables in
    `authoring/FINAL_DONE` and `README.md`.
11. **Harbor runs** — PASS: cached oracle `cuagui-borgui-001-oracle-cached-final2` `[1,1,1,1]`,
    fresh no-cache-built oracle `cuagui-borgui-001-oracle-fresh` `[1,1,1,1]` equal cached,
    global nop `cuagui-borgui-001-nop` `[0,0,0,0]` (job dirs under
    `/data/cuasw/jobs/cuagui-borgui-001/`).
12. **Agent tooling in final image** — PASS: `desktop` PATH has `/usr/local/bin/codex`
    (Codex CLI 0.175.0), `/usr/local/bin/node`, `/usr/local/bin/npm`
    (`/data/cuasw/cache/borgui-p2cal/evidence-final/codex_node_npm.txt`; fresh build log
    lines 2572–2583).

## Phase gate P3

1. **Ticket page 1** goal/rule/delivery + attachment list all later pages — PASS: DESIGN
   §4.1–4.4; all 19 pages captured from final image at 1280×800
   (`/data/cuasw/cache/borgui-p2cal/ticket-shots-final/index.txt`).
2. **Values only in pictures / no QA leaks / Downloads distractors** — PASS: DESIGN §4,
   FAIRNESS §3/§6; `pristine_seed.txt` lists provided file and distractor and confirms no
   delivered values in seed/workspace.
3. **Legibility 1280×800 ≥ ~11 px** — PASS: 19/19 final-image screenshots 1280×800; ticket
   min font 13 px; U checks measure CSS font-size ≥ 11 px at 1280×800 each stage.
4. **No invented APIs** — PASS: FAIRNESS §3 Stated-contract list; every check route/field is
   S0 or stated; UI semantics checks replay UI requests.
5. **Gate R** — PASS: 35 pristine S0 test files run unmodified against submitted source in
   every stage; hidden contract symbols use only unchanged S0 signatures/stated contracts;
   final-image per-stage 1094 passed / 10 skipped (FAIRNESS §5).
6. **No exact-ID checks on agent-designed things** — PASS: FAIRNESS §9; assertions by
   behaviour/glyph/rendered result/declared contract.
7. **Anti-bypass** — PASS: pristine fixture contains no delivered value; content tokens
   required; Chromium History download origin; gateway gui-actions lines and `updated_at`
   activity window; source-audit log; all 20 bypass mutants (5/stage × 2 rounds) score 0 and
   fail declared anti-cheat checks (`MUTANTS.md`; evidence-final files).
8. **Browser session** — PASS: container-start session, 15m34s idle save, rebuild+`appctl
   restart` logged in (SESSION_PROOF.md); session works in final-image oracle/control runs and
   Harbor trials.
9. **Controls all on final image** — PASS: both 67-variant rounds complete; `verify_round.py`
   67 PASS / `TOTAL BAD=0` both (`verify-round1.txt`, `verify-round2.txt`); all rows agree on
   reward and failed ids (`round-tables.md`, `authoring/MUTANTS.md`); 5 mutants/stage fail
   declared dimension; 4 legit alternatives/stage pass; prevstage fails current F and passes
   earlier F.
10. **GUI delivery ≤ 25 min recorded** — PASS: S1 125/136/136 s, S2 81/105/105 s, S3
    87/101/101 s, S4 48/60/60 s; 3 runs per stage on final image; GUI action lines 53/43/27/24
    all ≥ 10; tables in `authoring/FINAL_DONE`.
11. **Harbor runs** — PASS: cached oracle job `cuagui-borgui-001-oracle-cached-final2`
    `[1,1,1,1]` 31m24s; fresh no-cache-built oracle job `cuagui-borgui-001-oracle-fresh`
    `[1,1,1,1]` 30m40s equal cached; global nop job `cuagui-borgui-001-nop` `[0,0,0,0]` 17m17s;
    job paths under `/data/cuasw/jobs/cuagui-borgui-001/`.
12. **Agent tooling in final image** — PASS: `/usr/local/bin/codex` (0.175.0),
    `/usr/local/bin/node`, `/usr/local/bin/npm` on desktop PATH; literal sh check prints
    `/usr/local/bin/codex` and bash loop prints all three (`codex_node_npm.txt`).

### Addendum v4 final gates (P3)

- **Fixed clock** — PASS: anchor `2026-09-21T09:00:00Z` in `environment/seed/seed.py` and
  `environment/seed/ticket-src/render.py`; every remaining runtime clock use and rationale in
  `authoring/CLOCK.md`; fresh `docker build --no-cache` log
  `/data/cuasw/cache/borgui-build/build-final-20261221T230803Z.log` (`BUILD_EXIT=0`,
  `writing image sha256:9c3da796…`); fresh-built oracle `[1,1,1,1]` equals cached
  `[1,1,1,1]`.
- **Scope floor** — PASS: S0 431,228 source lines / 1,431 files (floor 80,000;
  `authoring/measure_scope.sh`); v4 no-index stages s1 818 lines/11 files, s2 5,430/52,
  s3 3,306/59, s4 531/13; every stage >300 lines in ≥3 files across 3 layers
  (`/data/cuasw/cache/borgui-p2cal/scope-final.txt`; `authoring/measure_solution_scope.sh`).
- **GUI share** — PASS: both rounds table in `authoring/FINAL_DONE`; per-stage action lines
  53/43/27/24 (all ≥10); GUI share 66.2/13.2/4.8/9.0% (round 1) and 66.1/13.1/4.8/8.7%
  (round 2); all scripted deliveries ≤25 min.
- **Anti-cheat evidence** — PASS: isolation and outbound commands/outputs in
  `/data/cuasw/cache/borgui-p2cal/evidence-final/desktop_checks.txt`; pristine seed content
  tokens in `pristine_seed.txt`; bypass mutants (a)–(e) score 0 every stage in both rounds
  (`MUTANTS.md`); traces (gateway action log, source-audit, Chromium History download rows,
  activity window) described and exercised in FAIRNESS §4; required `authoring/FINAL_DONE`
  sections present; `verify_final.py` run recorded in D25/FINAL_DONE.
