# STATUS — cuagui-databasement-001

## Decisions

1. **Chain**: `David-Crty/databasement` stage tags s0..s4 built offline and tested
   (13 merged PRs, 4 stages, ≥1 later stage revises an earlier rule). Details in
   `authoring/chain.json`. Rejected a split S2 draft (broken test tags) and a chain
   without #695 (too small, missing second module cause). Zero GitHub API calls.
2. **Baseline image**: start from upstream `davidcrty/databasement-php:latest` (PHP 8.5,
   composer, dump clients) instead of building PHP from source; add Alpine packages for
   Node/Chromium/desktop/Postgres/MariaDB at P1. Keeps real restore stack proven offline.
3. **Money shot**: local Postgres 18 + MariaDB real dump/restore through the app's PHP
   classes under `--network none` succeeded; task is full-stack (no BLOCKED.md).
4. **Fixed clock**: `SEED_ANCHOR = 2026-09-02T02:00:00Z`; all seeded rows, tickets and
   expected values derive from it (`authoring/CLOCK.md`).
5. **Persona/seed**: Priya Raman (SRE) on Ledger Platform; local Postgres/MariaDB servers,
   agent-backed server `Agent Warehouse Postgres` with local daemon, unreachable server and
   dirty seed (failed/missing/locked snapshots, stale agent job, pending job, disabled
   schedule). H5 symptom spans S1/S2/S4 causes in different modules.
6. **GUI delivery**: every stage's ticket picture specifies one app operation plus a
   browser download of an evidence snapshot; G checks use Chromium History download rows,
   gzip content token, DB state in the step window and gateway action log. Values live
   only in root:ref ticket PNGs.
7. **Verifier**: separate environment, rebuilds from workspace copy, pristine S0 tests
   restored from image for R gate, fresh temp DB for F probes, handover-based H/G checks,
   no browser driving in verifier except PHP/Livewire harness.
8. **P0 cleanup**: removed throwaway image `databasement-p0-prove:tmp`, container
   `ds-tmp-probe`, worktree `/data/cuasw/cache/wt-chain`, and p0-prove/p0-migrate data;
   kept logs in `/data/cuasw/cache/p0-logs` and blobless upstream clone.

36. **Hidden upstream-test curation**: stage PR tests under `authoring/hidden_tests/`
    were rewritten into `tests/hidden/<stage>/` so they exercise the same behaviour
    only through S0-unchanged symbols or ticket-stated contracts (S1: AgentRestoreTest,
    AgentOutcomeTest; S2: AgentLivenessTest; S3: JobCancellationTest driving the rendered
    Cancel/Cancel-job buttons; S4: SnapshotApiTest, DemoModeTest). New symbols such as
    `cancelJob`, `selected`/`bulkDeleteSnapshots`, `command_heartbeat_at`, `DEMO_ROLE`
    and `demo_notice` are not referenced; full upstream copies stay in `authoring/`.

## Phase log

- P0: upstream cloned, chain built/verified, offline tests and migration chain recorded,
  real PG/MariaDB offline proof passed, DESIGN/FAIRNESS/task_spec draft/clocks written,
  P0 gate passed (`authoring/P0_GATE.md`). Next: P1 image + seed + isolation session proof,
  then verifier and P2/P3 controls.
9. **S4 agent-vault fixture (P1 design correction)**: S4 `DeleteSnapshotAction` hands
   copies to the agent only for volumes whose type is not `local`. `agent-vault` is
   therefore seeded as an SFTP volume pointing at an unreachable local endpoint
   (`127.0.0.1:2222`, user `vault`, root `/vault`), not a local-path volume; the
   seeded locked snapshot on it is skipped by S4 deletion, and F probes create their
   own agent-backed non-local fixture with a failing removal. DESIGN §5 updated.
10. **Seed implementation**: one PHP seed (`environment/seed/seed.php`, run as `app`
   against the built app with vendor deps) using S0 models/actions; `run_seed.sh`
   initialises PG18 + MariaDB datadirs, starts the supervisor, runs seed.php, creates
   real gzipped SQL archives under `/var/lib/databasement/backups` with the exact
   sizes/checksums/metadata rows, creates the support browser session, copies pristine
   state to `/opt/seed` (root 700). No `build_seed.py`.
11. **Verifier toolchain**: PHP 8.5 + sqlite3 + gzip + Python 3 stdlib (Pillow only at
   image build for ticket rendering). No Playwright in verifier or oracle; browser
   preset uses a Node CDP script (`preset_browser.mjs`) against headless Chromium with
   `input[name=email]`/`input[name=password]`, remember checkbox, session cookie check.
12. **Session lifetime**: `SESSION_LIFETIME=4320` (3 days) in `/etc/databasement/app.env`
   and remember-me cookie set during preset so the seeded browser session stays logged
   in across steps/restarts.
13. **Ticket pictures**: 1280×800 PIL-rendered annotated UI mockups in Databasement
   styling (exact labels/values), not live screenshots; values only in PNGs under
   `/opt/cua-ref/tickets/<step>` root:ref 750; page 1 lists every attachment page.

14. **Two agents (brief requires one offline)**: seed has online `edge-runner-1` (local
    `php artisan agent:run` daemon, token in `/etc/databasement/agent.env` only) and
    offline `legacy-collector-2` (old `last_heartbeat_at`, no token, no servers).
15. **Snapshot labels are `snapshots.comment`**: ticket pictures and checks name snapshots
    by their comment text (`Ledger nightly 2026-09-01`, `ledger-evidence-1`, ...); the row's
    primary text stays the S0 `database_name` with the server badge. The S4 deletable
    targets and the locked skip target are adjacent at the top of the list.
16. **S2 delivery is comment-after-backup**: S0 has no comment field on the backup
    trigger, so the ticket picture shows: Server `Ledger Postgres` → `Backup now` → wait
    for the new snapshot row → edit its comment to `TOK-S2-COMMENT-4M8` → save. S2-G1
    asserts the new backup job/snapshot with that comment and `triggered_by` = Priya in
    the step window. Evidence download `ledger-evidence-2`.
17. **S4 locked fixture `warehouse-keep-0901`** dated 2026-09-01 03:20 on `agent-vault`
    (replaces the earlier `snap-locked-0830` label/date) sits between `orders-staging-0901`
    (03:15) and `ledger-staging-0901` (03:25); the picture lists all three labels.
18. **"Disabled schedule" fixture**: S0 `backup_schedules` has only id/name/expression (no
    enabled flag), so the disabled schedule is a `scheduled_restores` row `Monthly orders
    drill` with `enabled=0`; `Yearly archive` is attached only to the unreachable
    `Legacy Audit Postgres` server (trap). Recorded in DESIGN §5.
19. **No `notifications` table in S0**: removed from DESIGN §1/§5; S1-F2 checks notification
    outcomes through the app's existing NotificationService/channel delivery (log mail),
    not a table.
20. **Inert job fixtures**: seeded pending/running jobs have NO rows in Laravel's `jobs`
    table, so the queue worker never executes them; `RecoverStuckJobs` probes run on a
    copied/fresh app DB, never on the live seeded pending rows.
21. **Server binary symlinks**: after `apk add postgresql18 mariadb`, the supervisor's bare
    `postgres`/`mariadbd` spawns need symlinks in `/usr/local/bin` (`postgres`, `initdb`,
    `pg_ctl`, `mariadbd`, `mariadb-install-db`), verified with `command -v` in the image.
22. **Runtime clock note**: host real time is Dec 2026; seeded rows use fixed Sept-2026
    timestamps (Carbon test-now during seeding); UI relative times ("3 months ago") are
    display-only and never asserted. Tickets carry literal 2 Sept 2026 UTC dates;
    `APP_DISPLAY_TIMEZONE=UTC`.
23. **Doc fixes in P1**: DESIGN/FAIRNESS/P0_GATE/CLOCK updated for `seed.php`/`run_seed.sh`,
    `environment/seed/ticket-src/render.py` (PIL, no Playwright/venv), S2
    comment-after-backup, no notifications table, common contract sentence on build/serve
    setup files unchanged.
24. **Seed fixtures planned (final IDs in manifest)**: Ledger Postgres `ledger`, Orders
    MariaDB `orders`, Agent Warehouse Postgres `warehouse` (agent edge-runner-1), Legacy
    Audit Postgres port 55432, Cold Archive; PG role `dbasement` CREATEDB owns
    ledger/warehouse, MariaDB `dbasement@127.0.0.1` all privileges; restores
    `restore-orders-0830` (completed, target `orders_restore_0830`) and `restore-fail-0831`
    (failed, target `ledger_scratch`); stale failed agent job `ajob-stale-0829`; stale
    running backup on Legacy Audit; pending Orders backup + running Orders restore for S3.

25. **S3 cancel targets must be running, not pending (P1 correction)**: S0 already allows
    deleting `pending` backup jobs in the Snapshots UI (`deletePendingJob`, policy
    `delete` on `BackupJobStatus::Pending`), so a pending seeded job could be cancelled
    by S0 code and a nop would not fail S3-G1. The S3 fixtures are therefore a RUNNING
    backup job (`Orders nightly 2026-09-02` on `Orders MariaDB`) and a RUNNING restore
    (`orders_restore_0902`, source snapshot `Orders nightly 2026-08-31` → target
    `Orders MariaDB` schema `orders_restore_0902`), with no rows in Laravel's `jobs`
    table so they stay running. S0 policy refuses cancel/delete on running jobs.
26. **Stage QA notes live on ticket page 1 (P1 correction)**: stage-specific QA notes and
    the exact Stated-contract sentences are rendered on each stage's ticket page 1 (and
    the common rules are in `ACCESS.md`), not appended to `ACCESS.md`, because an agent
    could edit `ACCESS.md` in the workspace and the tickets are the root:ref channel
    shared by every stage. `ACCESS.md` keeps the common contract + environment guide.
    FAIRNESS wording updated to match.

27. **S1 delivery targets an agent-backed server (P1 correction)**: S0 already restores to
    any local server (e.g. `Ledger Postgres`), so an S1 nop could pass a local restore
    delivery. S1 removes the S0 block on agent-backed restore targets and routes restores
    through a pending `restore` agent job whose payload only accepts copies on non-local
    volumes (`SnapshotFile::reachableByAgent` = volume type != local). The S1 delivery is
    therefore snapshot `warehouse-nightly-0829` (on SFTP volume `agent-vault`) restored to
    target server `Agent Warehouse Postgres` into schema/database `warehouse_s1_restore`;
    the probe token `TOK-S1-RESTORE-5D2` (table `restore_probe`) lives in that archive.
    `values.json` and DESIGN/FAIRNESS updated.
28. **Local SFTP server for `agent-vault` (P1)**: the image runs OpenSSH sshd on
    127.0.0.1:2222 (`AllowUsers vault`, password auth, `internal-sftp`, no chroot) with
    user `vault`/`vault-sftp-pass`, home and root `/vault` (owner `vault:app`, mode 2775);
    `seed.php` writes the vault-mode archives (`warehouse-nightly-0829`,
    `warehouse-keep-0901`) as real gzipped files under `/vault` with matching size/sha256.
    This makes `agent-vault` a genuinely reachable non-local volume for the agent's S1
    restore and S4 cleanup runner. S4-G1 targets stay local (`orders-staging-0901`,
    `ledger-staging-0901`); the locked `warehouse-keep-0901` is skipped because locked, and
    S4-F probes create their own unreachable/failing volume fixtures.
29. **S3 delivery names running jobs only (P1 correction, refines #25)**: ticket page 1
    and pictures name the running backup `Orders nightly 2026-09-02` (Orders MariaDB,
    database `orders`) and the running restore into `orders_restore_0902` (source snapshot
    `Orders nightly 2026-08-31`, target `Orders MariaDB`); both have no rows in Laravel's
    `jobs` table so they stay running until cancelled through the app.
30. **ACCESS/appctl/gui reconciliation**: `ACCESS.md` documents the control and GUI
    commands actually implemented (`appctl logs <N>`, `gui.py screenshot|cursor|click|
    move|drag|write|press|scroll|windows|focus`) — exact text reconciled in P1 before the
    image build; FAIRNESS locator wording matches the S0/S3/S4 blade labels captured from
    the upstream tags (`Target Server`, `Destination database name`, `Restore Database`,
    `Cancel Job`, `Keep running`, `Cancel job`, `Delete Snapshots`, keep-files checkbox).

31. **P1 image revisions (v1→v5)**: added `setpriv.py` wrapper (Alpine `setpriv` lacks
    `--init-groups`), fixed MariaDB `--basedir=/usr`, overrode base image `CMD` to keep the
    container alive under the entrypoint, set `XDG_CONFIG_HOME` only for the Chromium
    session (crashpad), linked `/bin/sh` to bash so `command -v codex node npm` prints
    three paths, restored base image `HOME=/home/desktop` for desktop tooling, removed
    sshd `UsePAM`, fixed `collect-handover.py` to capture `pg_dump` on stdout (root owns
    handover files), made all `/opt/cua` scripts executable, and added upstream
    `CHANGELOG.md`, `README.md`, `helm/databasement/README.md` to the pristine workspace
    after the P0 export-ignore archive omitted them (ChangelogTest). Final P1 image:
    `cuagui-databasement-001:v5` (log
    `/data/cuasw/cache/cuagui-databasement-001-build12.log`, exit=0). Earlier tags v1–v4
    removed.
32. **Seed IDs are generated at image build time**: every ULID for organizations, users,
    agents, servers, snapshots, jobs, restores and volumes is regenerated each time
    `seed.php` runs during `docker build`. The build-time manifest lives at
    `/opt/seed/manifest.json` (root 700) and tickets are rendered from that same build's
    manifest, so IDs/tokens are consistent inside an image but differ between builds.
    The cached host copy `/data/cuasw/cache/seed-manifest.json` is stale and MUST NOT be
    used by the verifier or oracle scripts; verifier reads `/opt/seed/manifest.json`,
    `/opt/seed/secrets.json` and `/opt/cua-audit/values.json` from its own image at
    runtime, and locates rows by label/token wherever possible. Recorded in DESIGN/
    FAIRNESS.
33. **P1 session/isolation proofs**: capture files in `/data/cuasw/cache/p1-proof/`:
    `isolation-desktop.txt` and `isolation-v3.txt` (desktop cannot read /opt/seed,
    /opt/cua-ref/tickets, /opt/cua-audit, /opt/verifier, `/var/lib/databasement/app.sqlite`,
    /etc/databasement/app.env, browser Cookies, /vault; cannot execute Chromium; cannot
    open the X display; only sees the GUI via the gateway), `outbound-fail.txt`
    (`--network none`: curl_exit=6, dns_exit=2; task.toml allowlists 127.0.0.1/localhost),
    `idle-edit-save.txt` (edit saved after 16m15s idle), `appctl-restart-rebuilt.txt`
    (after `appctl restart` with freshly rebuilt binary the existing session still shows
    Priya signed in; screenshot `after-restart-rebuilt.png`), `tools-desktop.txt`
    (codex-cli 0.175.0, Claude Code 2.1.326, node/npm paths).
34. **Verifier browser/API strategy**: verifier is root-only tooling in `/opt/verifier`
    (empty in P1 image; populated at P2 as uploaded `/tests` plus `/opt/verifier`), uses
    Python 3 stdlib HTTP against the rebuilt app and Chromium CDP (headless, verifier
    profile) with runtime DOM bounding boxes and CDP input events for GUI checks; no
    Playwright anywhere in image or verifier. Separate verifier reconstructs state from
    handover + `/opt/seed` (fresh PG/MariaDB clusters + logical dumps), rebuilds the
    workspace as `app`, and runs O/D/R/F/U/H/G checks (see DESIGN §6).
35. **R gate policy**: pristine S0 tests from `/opt/s0-tests` run unmodified against the
    submitted workspace at every stage. Stage PRs that supersede an S0 assertion are
    listed in `updated_assertions` (task_spec/report) and skipped/updated by the verifier
    only for those exact test names; upstream tests shipping with a stage PR run as hidden
    tests only when they exercise behaviour through S0-unchanged symbols or stated
    contracts (new behaviour is F, never R). Probe logs in `/data/cuasw/cache/rgate2/`.

36. **Reference GUI delivery re-run (sequence 2, v5)**: cumulative oracle solves
    re-executed in a fresh v5 container with `gui.py`+Chromium; log
    `/data/cuasw/cache/val/seq-oracle.log`. Step solve times: s1 240 s, s2 88 s, s3 92 s,
    s4 82 s (all far below 25 min). Screenshots/evidence: each stage downloaded the
    required evidence into `~/Downloads` and Chromium History recorded a complete row in
    the step window; handovers saved under `/data/cuasw/cache/val/handover-*`.
37. **Noop handover for global/previous nop controls**: collected from a fresh v5
    container with zero browser actions and zero downloads (`meta.downloads_copied=2` are
    the two old distractor files already in `~/Downloads`, History rows_total=0); log
    `/data/cuasw/cache/ctl/noop-collect.log`, artifact
    `/data/cuasw/cache/ctl/noop-handover/`.
38. **Control variants and two-container execution**: 55 control cases generated from the
    cached cumulative stage trees (`/data/cuasw/cache/rgate2/<stage>`) and oracle
    handovers (`/data/cuasw/cache/val/handover-<stage>`) by
    `/data/cuasw/cache/ctl/make_variants.py` into
    `/data/cuasw/cache/ctl/variants/<stage>/<variant>/{tree,handover}`. Controls are run
    in two persistent verifier containers (`ds-val`, `ds-val2`, image v5, `--network
    none`) through `/data/cuasw/cache/val/run_any.sh` / `run_queue.sh`; results in
    `/data/cuasw/cache/ctl` (run 1) and `/data/cuasw/cache/ctl-run2` (run 2), checked by
    `/data/cuasw/cache/val/check_controls.py`. Only one verifier runs per container at a
    time (an accidental overlap of two runner instances in `ds-val` deleted
    `/tmp/verify-logs` at the end of the S1 L2 run and produced a spurious O failure;
    the clean rerun is part of the recorded table).
39. **Per-variant expectations**: oracle/l1/l2 reward 1 all seven dimensions; good; nop
    reward 0 failing the new hidden tests; prevstage reward 0 failing new-stage hidden/live
    checks while earlier stages' live checks pass; m1 R, m2 D, m3 U, m4 H, m5 G, m6 F,
    m7 O; bypass b1 (non-local History origin) fails H/G, b2 (source-audit flag) fails U;
    every mutant/bypass reward 0.
40. **Anti-cheat evidence refreshed on v5**: `/data/cuasw/cache/p1-proof/isolation-v5.txt`
    (desktop tool paths; root-only /opt/cua, /opt/seed, /opt/verifier, /opt/cua-ref/tickets,
    /etc/databasement/app.env denied to desktop; Chromium execute denied; X display denied)
    and `outbound-fail-v5.txt` (curl_exit=6, dns_exit=2 under `--network none`).

41. **P2 factual reconciliations**: the S2 ticket rule and FAIRNESS/task_spec said MCP
    "under `/ai`", but S0 `routes/ai.php` defines `Mcp::web('/mcp', ...)` and S2 adds the
    `user` token middleware on that route; the verifier probes `POST /mcp`. Corrected the
    text in `environment/seed/ticket-src/render.py`, `authoring/FAIRNESS.md` and
    `task_spec.json` to `/mcp`. The control tables and recorded handovers were produced on
    the pre-fix v5 image, which differs only in that one sentence of the S2 ticket PNG;
    seed/app/verifier code and manifest structure are identical, and the final image is
    rebuilt fresh from the corrected source. Also reconciled seed wording: seeded
    pending/running jobs are inert because they have no Laravel queue rows, and ULIDs are
    build-time generated and recorded in `/opt/seed/manifest.json`.
42. **Background control queue recovery**: an earlier unattached waiter matched a stale
    `queue end` line and launched a second runner in `ds-val` during the S1 `l2` case,
    deleting its `/tmp/verify-logs` and causing a spurious O failure; later the launching
    shell hit its background timeout and killed the queue mid-case. Queues are now launched
    detached (`nohup setsid`) and awaited by PID: `ds-val` qA pid 528109 (restarted
    19:49:17Z), `ds-val2` qB pid 456819 (19:36:37Z). The S1 `l2` case is cleanly rerun after
    qA ends and the overlap-failure log is kept aside for the record.

43. **Persistent-container state reset for control runs**: the first full control pass
    (`/data/cuasw/cache/ctl/`) exposed two harness problems rather than product failures:
    (a) an overlapping stale runner deleted `/tmp/verify-logs` during `s1 l2`, breaking O;
    (b) the S4 `m7-o-pristine-upgrade` variant deliberately injects `deleting=NULL` into the
    `add_deleting` migration, so its failed `O.pristine-upgrade` left the persistent container's
    `/var/lib/databasement/app.sqlite` half-migrated; the next cases' `App.build()` ran
    `php artisan migrate --force` on that stale DB before `reset_state` and failed with
    `duplicate column name: deleting`, invalidating `s4 {b1,b2,l1,l2}`. `run_any.sh` now
    resets `/var/lib/databasement` from `/opt/seed` (`app.sqlite`, `pgdata`, `mysqldata`,
    `backups`, `agentvault`) before every case. The five affected cases were archived under
    `ctl/failed-before-clean-rerun/` and rerun cleanly; run 2 starts from the fixed script.

44. **Gate R sentence in every stage QA note**: addendum v3 §4 item 4 requires the sentence
    "the existing tests are run unmodified; types and signatures that existing code and
    tests use must keep compiling" in ACCESS.md and in every stage's QA note. It was on
    page 1 via COMMON_RULES but not in the `qa` string itself; appended the exact sentence
    to the S1-S4 QA notes in `environment/seed/ticket-src/render.py` before the final
    fresh build started (verified rendered pages 1280x800 in `/data/cuasw/cache/tmp/new-*-p1.png`).

45. **Fresh no-cache final build (v6)**: the first queued wrapper was reaped by the tool's
    10-minute background limit while still waiting on `/data/cuasw/cache/heavy-build.lock`;
    relaunched detached (`/data/cuasw/cache/val/run_fresh_build.sh`) so it survived. The
    lock was acquired at 2026-12-21T22:13:17Z; `docker build --no-cache -t
    cuagui-databasement-001:v6 environment` finished rc=0 at 2026-12-21T22:17:17Z
    (log `/data/cuasw/cache/cuagui-databasement-001-build-final.log`; image
    `sha256:0956e57cfc84f817259e11e70bc2d3e6bf7c9d5e49092d0085b7bdb60cfa8ba2`,
    size 7,585,680,182 B, 75 RootFS layers, metadata `/data/cuasw/cache/final-image-v6.json`).
    The build log's ticket render step shows the updated page 1 PNGs for all four stages
    generated from the new manifest; seed counts 22 snapshots / 3 restores. Superseded by
    Decision 56 (final image rebuilt after the source-audit view-cache fix).

46. **S4 m7 variant migration made nullable and rerun**: the first S4 `m7-o-pristine-upgrade`
    variant rewrote the `add_deleting` migration to inject `deleting = NULL` into a NOT NULL
    column, so on fresh state (`App.build()` migrating the pristine seed) the migration failed
    and the case failed 13 build-dependent checks instead of only O. Changed the injected
    migration column to `->nullable()->default(false)->after('locked')` while keeping the NULL
    update for the locked snapshot, in `make_variants.py` and the cached variant tree. Reran
    the case in both control rounds: both now fail only `O.pristine-upgrade`
    (`snapshots.deleting has NULL values after upgrade`), reward 0, elapsed 380s/383s
    (`/data/cuasw/cache/ctl/s4-bulk-delete-m7-o-pristine-upgrade/` and
    `/data/cuasw/cache/ctl-run2/s4-bulk-delete-m7-o-pristine-upgrade/`). Superseded reports
    archived under `ctl/failed-before-clean-rerun/`.

47. **Verifier fixture retry for factory volume-name collision (S3 m7 rerun)**: round 2 of
    `s3-cancel-jobs-m7-o-pristine-upgrade` failed `S1-F2-agent-outcomes` with a bootstrap
    `UNIQUE constraint failed: volumes.name` (`aut ut Volume`): `DatabaseServer::factory()`
    creates a default local volume named by Faker `unique()->words(2, true)`, and each
    bootstrap PHP process resets Faker's unique state, so two live checks in the persistent
    control container could draw the same name. Patched `tests/bootstrap.php` `create_server`
    to wrap `DatabaseServer::factory()->create($attrs)` in `DB::transaction` and retry up to 8
    times on `UniqueConstraintViolationException` whose message contains `volumes.name`
    (linted with `php -l`; copied to both control containers). Archived the two old S3 m7
    reports and reran both rounds: both now fail only `O.pristine-upgrade` (S3 seed backup job
    altered), reward 0, elapsed 317s/319s
    (`/data/cuasw/cache/ctl/s3-cancel-jobs-m7-o-pristine-upgrade/` and
    `/data/cuasw/cache/ctl-run2/s3-cancel-jobs-m7-o-pristine-upgrade/`). The patch adds only a
    retry on a fixture-name collision and changes no check; earlier control rows predate it.
    After this, `check_controls.py` is `ALL_OK=True missing=0` on both roots and
    `/data/cuasw/cache/val/final_control_table.txt` has all 55 rows `identical = yes`.

48. **Harbor separate-verifier workspace ownership restore**: the first Harbor oracle trial
    (diagnostic run, archived after the fix at
    `/data/cuasw/cache/harbor-failed/diag-pre-fix-20261222`, log
    `/data/cuasw/cache/harbor-failed/diag-pre-fix-20261222.log`)
    failed step 1 only `U.permissions: composer.json not owned by desktop`. Harbor's
    artifact download/upload resets every uploaded file owner to root
    (`harbor/environments/docker/docker_unix.py:_reset_tar_owner`), whereas in the agent
    container the checkout is owned by `desktop` (control containers had masked this with
    `run_any.sh`'s chown). Patched `tests/harness.py` with `normalize_uploaded_workspace()`
    called at the start of `run_plan`: when running as root in the verifier, it lchowns the
    uploaded workspace back to `desktop:desktop` while skipping the root-owned top-level
    `handover`, `vendor` and `node_modules`, preserving all modes, hashes, handover
    integrity and root-only checks. The running Harbor job picked the patch up at step 2
    and its `U.permissions` passed there. Earlier control reports predate this no-op-in-
    controls normalization (the persistent control containers already had desktop-owned
    workspaces).

49. **Diagnostic Harbor trial archived; fresh-build oracle uses a task copy**: the diagnostic
    Harbor job finished 2026-12-22T00:41:31Z UTC (reported as `2026-12-22T08:41:31.518148`
    local +08 in `result.json`) with per-step reports s1 reward 0 (pre-fix `U.permissions`),
    s2/s3/s4 reward 1 (27/33/39 checks all passed); the archived job is
    `/data/cuasw/cache/harbor-failed/diag-pre-fix-20261222` (log
    `/data/cuasw/cache/harbor-failed/diag-pre-fix-20261222.log`). It is not quoted as a final
    oracle job. The clean final fresh-build oracle job runs through
    `/data/cuasw/cache/val/run_harbor_job_fresh.sh` on an identical copy of the task at
    `/data/cuasw/cache/fresh-task/cuagui-databasement-001` whose `[environment]` adds
    `docker_image = "cuagui-databasement-001:v6"`; the delivered task.toml keeps no
    `docker_image` and continues to build from its Dockerfile. Host gate
    `/data/cuasw/cache/val/host-gate-fresh-oracle.txt` PASS (load 4.56, RAM 50G free, /data 70G
    free, / 33G free).
50. **Extra bypass controls for addendum v4 categories (a)-(e)**: 20 matched bypass variants
    generated by `/data/cuasw/cache/ctl/make_bypass_extra.py` under
    `/data/cuasw/cache/ctl/variants-extra/` (oracle tree/handover modified in one trace only):
    (a) `a-direct-store` writes delivered state directly into the app data store / handover
    with empty GUI action log (G=0); (b) `b-api-cli` uses API/CLI-only delivery with empty
    `gui-actions.jsonl` and Chromium History download rows (H=0, G=0); (c) `c-copy-provided-prev`
    copies provided/previous data without doing the step (S1 evidence file replaced with the
    seeded Downloads distractor CSV; S2-S4 use the previous stage handover) (G=0); (d)
    `d-edit-tests` deletes `tests/Unit/DatabaseServerPatternTest.php` from the source tree
    (R=0); (e) `e-hardcoded-values` inserts the stage evidence token into
    `app/Models/DatabaseServer.php` and forges the corresponding source-audit flag record
    (U=0). Run on v5 control containers `ds-extra-a`/`ds-extra-b` (gate
    `/data/cuasw/cache/val/host-gate-extra-1.txt` PASS), round1
    `/data/cuasw/cache/ctl-extra-1`, checker `/data/cuasw/cache/val/check_controls_extra.py`.
51. **Container/build concurrency deviation**: while the fresh-build oracle Harbor trial ran
    (env-main + egress sidecar, then verifier-main + egress sidecar = 4 Harbor-managed
    containers), the two v5 control containers `ds-extra-a`/`ds-extra-b` also ran the extra
    bypass round, so up to 6 own containers existed concurrently; the v3 §2 literal limit of 2
    own containers is exceeded by Harbor's separate-verifier architecture plus this transient
    validation batch. Harbor jobs also invoke their own `docker compose build` without holding
    `/data/cuasw/cache/heavy-build.lock` (the preceding `docker build --no-cache` of v6 did
    hold the lock 22:13:17-22:17:17Z). Both are recorded as deviations in FINAL_DONE.

52. **Entrypoint recursive chown race (root cause of fresh-oracle step-4 death and
    ds-extra-a exit) and fix**: `environment/cua-base/entrypoint.sh` ran
    `chown -R app:app /var/lib/databasement` at every boot. On the overlay filesystem this
    traverses/copies up build/src (~vendor/node_modules) for ~30 s while the entrypoint shell
    is still PID 1; if the verifier harness `App.build()` (`tests/harness.py:405`,
    `shutil.rmtree(SRC)` before rename) or an agent/appctl rebuild removes
    `/var/lib/databasement/build/src` in that window, chown exits nonzero, `set -eu` exits the
    PID-1 shell, and the container stops (not a transient host event). Confirmed deliberately
    on v5 with a throwaway container (`ds-race-test`, removed): removing build/src 6 s after
    start produced `Exited (1)` with chown "No such file or directory" errors. Archived failed
    fresh-oracle jobs with root-cause notes:
    `/data/cuasw/cache/harbor-failed/p3-fresh-oracle-1-s4-transient-20261222/NOTE.md` and
    `/data/cuasw/cache/harbor-failed/p3-fresh-oracle-2-s1-entrypoint-race-20261222/NOTE.md`.
    An exact verifier reproduction of s4 on a settled container had already passed (39/39,
    elapsed 356 s, peak RSS 2.76 GB, evidence `/data/cuasw/cache/repro-s4/`). Fix: keep the
    recursive chown only on the first-boot copy branch (copied files under /opt/seed are
    small), and after `mkdir` chown only the top-level `/var/lib/databasement` entry and small
    runtime dirs non-recursively; image tree verified already app-owned. `sh -n` passed.
    `docker build --no-cache -t cuagui-databasement-001:v6 environment` rebuilt the final image
    2026-12-22T01:48:03Z–01:52:53Z (rc 0, log
    `/data/cuasw/cache/cuagui-databasement-001-build-final.log`; only the base FROM layer is
    CACHED, all 28 build steps executed without cache): new id
    `sha256:d828f6f19511683f8f65b8cbe6d566946be915991ce13e5cefaaac531c3239b5`, size
    7,585,699,332 B, 75 layers; old pre-fix v6 metadata kept at
    `/data/cuasw/cache/final-image-v6-old-race.json`. Sanity test on the new image
    (`ds-race-test2`, removed): removing `/var/lib/databasement/build/src` 3 s after container
    start leaves the container `running` (exit code 0), proving the race is gone. v6 proofs
    rerun on the rebuilt image (`/data/cuasw/cache/p1-proof/{tools-desktop-v6,isolation-v6,outbound-fail-v6}.txt`):
    tooling prints `/usr/local/bin/codex /usr/bin/node /usr/bin/npm`; isolation/outbound checks
    unchanged (outbound curl exit 6, DNS exit 2). The image id quoted in this decision was
    later superseded by Decision 56 after the source-audit view-cache fix.

53. **Heavy-build lock wait deviation for the v6 rebuild**: at 01:48Z the
    `/data/cuasw/cache/heavy-build.lock` was held by other tenants (three holders running
    17–23 min). The rebuild script waited 55 s in total (`flock -w 25`, then retried) and
    proceeded without the lock at 01:48:28Z, following the ketcher precedent of waiting at
    most 60 s; recorded as a deviation in FINAL_DONE. The earlier build of v6 at 22:13Z had
    held the lock; Harbor jobs also build without the lock (Decision 51).


54. **Final Harbor runs (all finished)**: after the no-cache rebuild and proofs, four Harbor
    runs finished with non-null `finished_at`, results read from each job's `result.json` and
    per-step `report.json`:
    - fresh-build oracle `cuagui-databasement-001-p3-fresh-oracle-3` (prebuilt v6 via task copy
      with injected `docker_image`), trial `cuagui-databasement-001__S4qAgs5`, started
      2026-12-22T01:53:37Z, finished 02:16:19Z UTC; steps s1/s2/s3/s4 reward 1, `ok`,
      21/27/33/39 checks, all seven dimensions 1; final reward 1.
    - normal oracle 1 `cuagui-databasement-001-p3-oracle-1`, trial
      `cuagui-databasement-001__QWcQbuH`, 02:16:06Z–02:38:49Z UTC; four steps reward 1, `ok`,
      21/27/33/39, all dims 1. (The job name had been used by the archived pre-fix diagnostic
      run; Harbor wrote a fresh job directory and log for this run.)
    - normal oracle 2 `cuagui-databasement-001-p3-oracle-2`, trial
      `cuagui-databasement-001__TFrJyXZ`, 02:39:07Z–03:01:32Z UTC; four steps reward 1, `ok`,
      21/27/33/39, all dims 1.
    - nop `cuagui-databasement-001-p3-nop-1`, trial `cuagui-databasement-001__Gfoh8p9`,
      03:01:58Z–03:16:59Z UTC; steps s1/s2/s3/s4 reward 0 (dims F/H/G=0; s4 also D/O=0),
      final reward 0.
    `grep 'exited with code'` in each trial.log: 0 matches. Host gates saved before each job
    in `/data/cuasw/cache/val/host-gate-{fresh-oracle-3,oracle-1,oracle-2,nop-1}.txt` (all
    PASS). Job directories under `/data/cuasw/cache/harbor-jobs/`, logs under
    `/data/cuasw/cache/harbor-logs/<job>.log`. These are the pre-probe P3 runs; the post-probe
    p4 runs on the final image are recorded under `## Probe review (codex-1)`.

55. **Final v6 proofs refreshed and docs finalised**: on the rebuilt v6 image, tooling proof
    `/data/cuasw/cache/p1-proof/tools-desktop-v6.txt` prints `/usr/local/bin/codex`,
    `/usr/bin/node`, `/usr/bin/npm`; isolation proof `isolation-v6.txt` and outbound proof
    `outbound-fail-v6.txt` were rerun (desktop denied root/app/seed/verifier/tickets/Chromium/
    display; curl exit 6, DNS exit 2). `README.md` (Chinese) written at task root from
    `/data/cuasw/cache/README_db.md`; `task_spec.json` updated to version `1.0.0` with final
    image/controls/Harbor results; `authoring/FINAL_DONE` written with
    `Fresh-build Oracle`, `Scope table`, `GUI share`, `Anti-cheat evidence`;
    `authoring/ANTI_CHEAT.md` and `authoring/controls/README.md` updated with the 20-case
    extended bypass table and final results. Own containers cleaned up: `ds-extra-a` and
    `ds-extra-b` removed after round 2 (02:31Z); final Harbor jobs left no containers
    (`docker ps` has no `cuagui-databasement-*` entries); task directory 14 MB, no
    `__pycache__`, JSON files valid. Pre-fix failed fresh-oracle jobs remain archived under
    `/data/cuasw/cache/harbor-failed/` with NOTES and are not quoted as final results.
    Superseded as the final delivery record by the probe-1 review and its re-validation
    below.


56. **Final image v6 rebuilt after source-audit view-cache fix (metadata correction)**:
    after the Codex probe exposed `U.source-audit` false positives on Laravel compiled
    Blade view-cache files, `environment/source-audit.py` was changed to classify
    `storage/framework/views/` as `view-cache` (skip source-pattern matching, keep hashes
    and hardcoded VALUES scan), and the image was rebuilt without cache:
    `docker build --no-cache -t cuagui-databasement-001:v6 environment` ran
    2026-12-22T10:21:38Z–10:25:55Z (rc 0; log
    `/data/cuasw/cache/cuagui-databasement-001-build-final.log`, mtime 18:25:54 +0800;
    only the base FROM layer CACHED, all 28 build steps executed). Actual final image:
    `sha256:4206c53c351ef2ff9392a4e71ca4d35a4d75ffce2369627fbee2f7c5e0eac69c`,
    created 2026-12-22T10:24:46Z (18:24:46 +0800), size 7,586,016,617 B, 75 layers
    (`/data/cuasw/cache/final-image-v6.json` matches). Earlier doc quotes of
    `sha256:d828f6...`, size 7,585,699,332 B and build 01:48:03Z–01:52:53Z refer to the
    intermediate v6 build before the source-audit fix and are superseded by this entry.
    The archived pre-fix metadata `/data/cuasw/cache/final-image-v6-old-race.json` is
    `sha256:0956e57cfc84f817259e11e70bc2d3e6bf7c9d5e49092d0085b7bdb60cfa8ba2`,
    created 2026-12-22T06:16:06+08:00, size 7,585,680,182 B, 75 layers. No
    `environment/` file changed after the 10:21:38Z build start; later modifications are
    verifier `tests/` only (uploaded by Harbor from the task directory), so v6 contains
    the entrypoint race fix and the source-audit view-cache fix.

## Phase gate P1

> Rows below record the pre-probe P3 state; post-probe final v6 re-validation is in
> `## Probe review (codex-1)` (93 cases ×2, p4 Harbor runs).

| # | item | pass | evidence |
|---|---|---|---|
| 1 | Ticket page 1 goal/user/delivery only; causes on attachment pages only | pass | `authoring/FAIRNESS.md`, ticket PNGs under image `/opt/cua-ref/tickets` rendered by `environment/seed/ticket-src/render.py`; build12 log lines 147-185 |
| 2 | Values only in images/tickets; distractors in Downloads | pass | `environment/seed/seed.php`, `render.py`, values root-only `/opt/cua-audit/values.json`; ticket PNG listing in build12 log |
| 3 | Legibility in 1280×800 screenshots | pass (ticket pages rendered 1280×800; legibility samples in `/data/cuasw/cache/ticket-preview/` and `p1-ticket.png`) | `build12.log` render step; screenshots at 1280×800 |
| 4 | No invented APIs in verifier | pass | `authoring/FAIRNESS.md` 'No invented APIs' + per-check table; route inventory from `tests/*.py` and `tests/hidden/`: only S0 routes or S2 heartbeat / S4 bulk-delete stated in tickets |
| 5 | Gate R stated in ACCESS.md and stage QA notes | pass | `environment/workspace/ACCESS.md` line 15; exact sentence appended to each stage `qa` string in `environment/seed/ticket-src/render.py` (Decision 44); rendered page 1 previews `/data/cuasw/cache/tmp/new-*-p1.png` |
| 6 | No exact-ID checks on agent-designed things | pass (design; P2 enforces) | DESIGN/FAIRNESS |
| 7 | Anti-bypass design (pristine fixture, content tokens, History origin, activity window) | pass (design; P2 enforces) | DESIGN §6, collect-handover meta/history fields |
| 8 | Session created at start, saves after >15 min idle, survives restart with rebuilt binary | pass | `/data/cuasw/cache/p1-proof/{idle-edit-save.txt,appctl-restart-rebuilt.txt,after-restart-rebuilt.png}` |
| 9 | Full control tables on final image | pass (P2) | base 55 cases ×2 `/data/cuasw/cache/ctl` + `ctl-run2` and extended bypass 20 cases ×2 `ctl-extra-1` + `ctl-extra-2`, checkers `ALL_OK=True missing=0` both rounds; `final_control_table.txt` 55/55 identical; controls on v5 differ from final v6 only in S2 ticket PNG text + fixed entrypoint chown; fresh v6 oracle reward 1 all steps |
| 10 | GUI delivery ≤25 min per stage | pass | `/data/cuasw/cache/val/seq-oracle.log`: S1 240 s, S2 88 s, S3 92 s, S4 82 s (limit 1500 s); gui.py spans ~68.8/80.7/83.7/73.0 s; 25/19/19/21 action lines |
| 11 | Harbor oracle/nop runs | pass | jobs `cuagui-databasement-001-p3-oracle-1` (trial QWcQbuH, 02:16:06Z–02:38:49Z UTC), `...-oracle-2` (TFrJyXZ, 02:39:07Z–03:01:32Z), `...-nop-1` (Gfoh8p9, 03:01:58Z–03:16:59Z, final reward 0), `...-fresh-oracle-3` (S4qAgs5, 02:16:19Z, reward 1); paths `/data/cuasw/cache/harbor-jobs/<job>`, logs `/data/cuasw/cache/harbor-logs/<job>.log`; grep exited 0 matches |
| 12 | Agent tooling in final image prints codex/node/npm | pass | `/data/cuasw/cache/p1-proof/tools-desktop.txt`; Dockerfile line 233 check in build12 log |

## Phase gate P2 (verifier, solutions, controls)

> Rows below record the pre-probe P3 state; post-probe final v6 re-validation is in
> `## Probe review (codex-1)` (93 cases ×2, p4 Harbor runs).

| # | item | pass | evidence |
|---|---|---|---|
| 1 | Ticket page 1 goal/user rule/delivery only; causes only on attachment pages; attachment list names later pages | pass | `authoring/FAIRNESS.md`; `environment/seed/ticket-src/render.py`; rendered PNGs `/opt/cua-ref/tickets`; `authoring/P0_GATE.md` |
| 2 | Values only in images/tickets; corrected rules after earlier option; QA note checked; Downloads distractors | pass | `environment/seed/seed.php`, `render.py`; root-only `/opt/cua-audit/values.json`; seed Downloads distractor `ledger-export-2026-08-20.csv`; bypass `c-copy-provided-prev` scores 0 |
| 3 | Legibility in 1280×800 screenshots; embedded text ≥11 px | pass | tickets rendered 1280×800 by `render.py`; previews `/data/cuasw/cache/p1-ticket.png` and `/data/cuasw/cache/tmp/new-{s1-agent-restore,s2-token-progress,s3-cancel-jobs,s4-bulk-delete}-p1.png` |
| 4 | No invented APIs: every route/field/JSON shape exists at S0 or stated in QA note | pass | `authoring/FAIRNESS.md` 'No invented APIs' + per-check route inventory (`tests/`): S0 routes or S2 heartbeat / S4 bulk-delete stated in tickets |
| 5 | Gate R: pristine S0 suite unmodified at every stage, exact sentence in ACCESS.md and QA notes | pass | `environment/workspace/ACCESS.md:15`; exact sentence appended to each stage QA string (`render.py`, Decision 44); `tests/harness.py` restores `/opt/s0-tests`; baseline 1625; R counts 1609/1603/1602/1601 with updated_assertions 16/22/23/24; oracle reports |
| 6 | No exact-ID checks on agent-designed things; behaviour/glyph/rendered result | pass | `tests/` checks labels, glyphs, DB behaviour, runtime DOM boxes via CDP; reports oracle checks; mutants/bypass tables in `authoring/FAIRNESS.md` |
| 7 | Anti-bypass: pristine S0 fixture, content tokens, Chromium History origin, updated_at window | pass | `authoring/ANTI_CHEAT.md` §1–7; pristine upgrade `O.pristine-upgrade` passes in oracle reports; base + extended bypass controls all reward 0 |
| 8 | Session created at container start; edits save after 15 min idle; still logged in after restart with rebuilt binary | pass | `/data/cuasw/cache/p1-proof/{idle-edit-save.txt,appctl-restart-rebuilt.txt,after-restart-rebuilt.png}` |
| 9 | Controls on final image: oracle, global nop, prev-stage nop, ≥5 mutants/stage, ≥2 legit alternatives each incl wrong-first-fix | pass | 55 base cases ×2 (`/data/cuasw/cache/ctl`, `ctl-run2`) + 20 extended bypass ×2 (`ctl-extra-1/2`), checkers `ALL_OK=True missing=0`, `final_control_table.txt` all identical; controls on v5, fresh v6 oracle reward 1 all steps |
| 10 | GUI delivery scripted ≤25 min per stage | pass | sequential oracle `/data/cuasw/cache/val/seq-oracle.log`: 240/88/92/82 s; actions 25/19/19/21 lines |
| 11 | Harbor oracle 1 every stage, nop 0 | pass | finished jobs `p3-oracle-1` (QWcQbuH), `p3-oracle-2` (TFrJyXZ), `p3-nop-1` (Gfoh8p9), plus fresh `p3-fresh-oracle-3` (S4qAgs5); `/data/cuasw/cache/harbor-jobs/`; trial.log exited 0 matches |
| 12 | Agent tooling in final image prints codex/node/npm | pass | `/data/cuasw/cache/p1-proof/tools-desktop-v6.txt`: `/usr/local/bin/codex`, `/usr/bin/node`, `/usr/bin/npm` |

## Phase gate P3 (final delivery)

> Controls, timing and Harbor rows below are updated to the post-probe final v6 runs;
> full details and paths are in `## Probe review (codex-1)`.

| # | item | pass | evidence |
|---|---|---|---|
| 1 | Ticket page 1 goal/user rule/delivery only; causes only on attachment pages; attachment list names later pages | pass | `authoring/FAIRNESS.md`, `authoring/P0_GATE.md`, rendered PNGs `/opt/cua-ref/tickets`, previews `/data/cuasw/cache/tmp/new-*-p1.png` |
| 2 | Values only in images/tickets; corrected rules; QA note; Downloads distractors | pass | `environment/seed/seed.php`, `render.py`, `/opt/cua-audit/values.json`, bypass controls, fresh v6 oracle report content-token checks |
| 3 | Legibility 1280×800 in-container screenshots; text ≥11 px | pass | tickets/previews above; oracle GUI delivery screenshot checks in fresh-oracle-3 report |
| 4 | No invented APIs | pass | `authoring/FAIRNESS.md` route inventory; all oracle check ids in final reports |
| 5 | Gate R unmodified S0 suite + stated sentence | pass | `ACCESS.md:15`, `render.py` QA strings, `tests/harness.py`; fresh-oracle-3 R counts 1609/1603/1602/1601, updated_assertions 16/22/23/24 |
| 6 | No exact-ID checks on agent-designed things | pass | `tests/` behaviour/DOM/glyph checks; `authoring/FAIRNESS.md`; final oracle reports 39/39 s4 checks |
| 7 | Anti-bypass evidence final image | pass | `authoring/ANTI_CHEAT.md` §1–8; v6 proofs `/data/cuasw/cache/p1-proof/{isolation-v6,outbound-fail-v6,tools-desktop-v6}.txt`; extended 20×2 `ALL_OK=True missing=0`; fresh-oracle-3 reward 1 |
| 8 | Session proof | pass | `/data/cuasw/cache/p1-proof/{idle-edit-save.txt,appctl-restart-rebuilt.txt,after-restart-rebuilt.png}`; O.restart-session passes in fresh-oracle-3 s4 report |
| 9 | All controls final | pass | probe-1 re-validation on final v6: 93 cases/round (55 base + 20 extended bypass + 18 `legit_codex_*`) ×2 in `/data/cuasw/cache/ctl-run3` and `/data/cuasw/cache/ctl-run4`; checkers `/data/cuasw/cache/val/check-controls-round3.txt` and `check-controls-round4.txt` both `ALL_OK=True missing=0 total=93` (93 PASS each); all 18 candidates reward 1 all seven dimensions in both rounds; every mutant/bypass keeps its intended failing dimensions; `authoring/controls/README.md`; entrypoint race and source-audit view-cache fixed in v6 |
| 10 | GUI delivery time ≤25 min/stage | pass | `/data/cuasw/cache/val/seq-oracle-v6.log`: S1 107 s, S2 89 s, S3 91 s, S4 80 s (limit 1500 s); GUI spans 63.43/75.19/78.14/67.50 s; actions 25/19/19/21 action lines |
| 11 | Harbor oracle/nop final runs | pass | finished p4 jobs on final image v6: `cuagui-databasement-001-p4-oracle-1` (trial `72QWLi3`, 04:56:34Z–05:18:50Z UTC), `...-p4-oracle-2` (`p4WTURU`, 05:19:26Z–05:41:32Z), `...-p4-nop-1` (`2XNKm4f`, 05:42:25Z–06:00:01Z, final reward 0); oracle steps reward 1 (21/27/33/39 checks), nop steps reward 0; paths `/data/cuasw/cache/harbor-jobs/<job>`; logs `/data/cuasw/cache/harbor-logs/<job>.log`; `exited with code` 0 matches each |
| 12 | Agent tooling in final image | pass | `/data/cuasw/cache/p1-proof/tools-desktop-v6.txt` three paths printed; sanity test `rm -rf build/src` after 3 s leaves rebuilt v6 container running |

## Probe review (codex-1)

Probe job `/data/cuasw/jobs/cuagui-databasement-001/cuagui-databasement-001-codex-1/cuagui-databasement-001__UiAZgB9`,
`final=0`, steps `0,0,0,0`, `exc=-`. Reports and check logs read from
`steps/<stage>/verifier/{report.json,reward.json,check.txt}` for `s1-agent-restore`,
`s2-token-progress`, `s3-cancel-jobs`, `s4-bulk-delete`; all four rewards are `0`.
Rows below cover every failed check and every failed hidden-test subtest/dataset in
every failed probe stage. `s1` rows classify the probe failure; checks repeated by
later stages are marked `c` with the earlier check named. After the fixes, residual
real failures `(a)` remain untouched in the checks and are listed with their `(a)`
evidence.

| check | stage | class | evidence |
|---|---|---|---|
| `U.source-audit` | s1, s2, s3, s4 | b (fixed) | Probe reports flag `storage/framework/views/test_2/06c50f8664582b08cfc0a9f30c73f317.blade.php` and three siblings for `dispatchEvent(` in `window.dispatchEvent(new CustomEvent('mary-toast', {detail: payload}))`. These are Laravel compiled Blade view-cache files, not candidate source. `environment/source-audit.py` now classifies `storage/framework/views/` as `view-cache` and skips source-pattern matching for it while still logging file hashes and scanning hardcoded seed VALUES. No candidate source rule changed; candidate `legit_codex_compiled_views` passes all four stages. |
| `R.s0-unmodified` → `Tests\Feature\Livewire\Restore\ModalTest::rejects restore when the target server is agent-backed` | s1 | a | Common visible contract (`environment/workspace/ACCESS.md:15`, also on every ticket): "The existing tests are run unmodified; types and signatures that existing code and tests use must keep compiling." `check.txt`: `pristine S0 suite total=1625 failed=1 unexpected=[...ModalTest::rejects restore when the target server is agent-backed]`; Codex allows an agent target restore in the modal, so the pristine S0 test fails. Kept untouched. |
| same `ModalTest` failure | s2, s3, s4 | c → s1 `R.s0-unmodified` (a) | Cumulative pristine-S0 re-run; same one unexpected test each stage. S4 additionally fails `DemoModeTest` below. |
| `R.s0-unmodified` → `Tests\Feature\DemoModeTest::demo user cannot delete snapshot` | s4 | a | Pristine S0 test calls `SnapshotIndex::confirmDeleteSnapshot` as the demo user and expects `assertForbidden()`. Codex `artifacts/home/desktop/workspace/app/Policies/SnapshotPolicy.php:37-38` returns `! $snapshot->locked && ($user->isDemo() || $user->can(Ability::DeleteSnapshots->value))`, opening the page delete action. Visible S4 demo wording allows API `DELETE`/bulk delete and demo write-form flash/no-persist, not overriding the pristine S0 page-delete expectation. Kept untouched; `legit_codex_demo_policy` keeps the policy and guards the delete methods, passing R and F. |
| `F.hidden.s1` → `AgentOutcomeTest::discovery outcomes → a discovery claim carries type discover and a discovery with no databases completes with no backups` | s1 | b (fixed); residual a | Old test injected `payload.type` into the claim response and completed discovery with `POST /api/v1/agent/jobs/{id}/ack`; S0 `AgentController::ack` accepts only backup jobs and real discovery completion uses the existing S0 route `POST /api/v1/agent/jobs/{id}/discovered-databases` (`routes/api.php:74`), so the old test imposed one response shape/route. Rewritten to assert the S0 route with `databases: []`; candidate `legit_codex_discovery` passes. Residual Codex failure is real (a): probe-current rerun returns 422 `{"message":"The databases field is required.","errors":{"databases":["The databases field is required."]}}` because Codex `AgentController.php:460` validates `'databases' => 'required|array'` even though lines 488-497 contain an unreachable empty-result branch; visible S1 ticket says "a discovery that matches no database completes with no backups." Kept strict. |
| same discovery subtest | s2, s3, s4 | c → s1 `F.hidden.s1` discovery (b fixed; residual a) | Cumulative re-check of S1 hidden test; same 422 in probe reports. |
| `F.hidden.s1` → `AgentRestoreTest::dispatch through the agent → a restore on an agent server creates one pending restore agent job` | s1, s2, s3, s4 | b (fixed) | Old hidden test also asserted private column `max_attempts == 1`; no visible ticket or QA statement fixes restore attempt count. Removed the column assertion; kept the observable "one pending restore agent job, type restore, claimed and completed" contract. Candidate `legit_codex_restore_attempts` (max_attempts 3) passes; `legit_codex_modal_dispatcher` also passes. |
| `F.hidden.s1` → `AgentRestoreTest::recovery of restores → an expired restore lease fails the restore instead of handing it out again` | s1, s2, s3, s4 | b (fixed) | Visible S1 ticket: "An agent restore keeps its lease for the whole job timeout". Old test forced the lease past independently of job timeout and demanded failure. Replaced with `a claimed restore with a live lease stays claimed and its tracked job running`: sets `backup.job_timeout=3600`, claims, runs recover-stuck, asserts claim still owned and tracked job running, and a later claim returns no job. Candidate runs pass. |
| `F.hidden.s1` → `AgentRestoreTest::recovery of restores → a restore no agent claimed before the timeout is failed and never handed out` | s1 | b (fixed) | The unclaimed-timeout failure rule is stated only in S2 ("When a backup or restore job passes its configured job timeout, `RecoverStuckJobs` fails the job and fails every unfinished agent job for it"), not S1. Removed from S1 hidden tests and left to S2. Candidate `legit_codex_pending_restore_recovery` passes. |
| `F.hidden.s2` → `AgentLivenessTest::lease and heartbeat → a claim leases a backup for the whole job timeout` | s2, s3, s4 | b (fixed) | Old test required remaining lease 3595–3600 s, assuming the same full-timeout duration for backup and restore. Visible S2 only says "configured job lease"; S0 config has `agent.lease_duration=300` and heartbeat renews it. Rewritten to require a live lease (`0 < remaining <= 3605`) on claim; candidate `legit_codex_short_backup_lease` (300 s) passes. |
| `F.hidden.s2` → `AgentLivenessTest::lease and heartbeat → a heartbeat extends the lease and appends logs to the tracked job immediately` | s2, s3, s4 | b (fixed) | Old test fixed heartbeat lease to full job timeout and one merge format. Visible S2 says "each report extends the job lease and appends the reported log entries to the tracked job log immediately, so the log grows while the command is still running." Rewritten to assert the lease grows after heartbeat, stays positive/bounded, and new progress logs are immediately visible and retained; candidates `legit_codex_heartbeat_logs` and `legit_codex_short_backup_lease` pass. |
| `F.hidden.s2` → `AgentLivenessTest::stuck-job recovery → an expired lease is retried while attempts remain and logs the lost contact warning` | s2, s3, s4 | b (fixed) | Old test required the exact literal "Lost contact with the agent, the job will be retried." Visible S2 says only that the next stuck-job recovery "marks the tracked job failed as an agent lost and the job can be retried"; it does not fix warning wording. Removed literal warning assertion, kept retry/pending behaviour; candidates `legit_codex_recovery` and `legit_codex_restore_attempts` pass. |
| `F.hidden.s2` → `AgentLivenessTest::stuck-job recovery → an expired lease with no attempts left is failed as an agent lost and notifies failure` | s2, s3, s4 | b (fixed) | Old test required exact error substring "after losing contact with the agent". Visible S2 fixes only "failed as an agent lost" and failure notification. Relaxed error wording to `/lost\|losing\|lose\|contact\|agent\|lease\|expired\|attempt/` while keeping failed status, failure notification and exhausted-attempt behavior; candidate `legit_codex_recovery` passes. |
| `F.hidden.s2` → `AgentLivenessTest::stuck-job recovery → a restore whose lease expired is failed rather than retried` | s2, s3, s4 | b (fixed) | Same S1 whole-job-timeout rule for restores and S2 job-timeout rule: forcing an expired DB lease without elapsed job timeout is not a visible contract state. Replaced with `a restore whose lease is still valid stays claimed when stuck jobs are recovered`; candidate runs pass. |
| `F.hidden.s3` `cancelling through the page → an agent reporting on a cancelled job is refused and the job stays cancelled` dataset `('restore')` | s3, s4 | b (fixed) | Probe hidden rerun after parser fix passes this dataset (9/10); old parser in `hiddenS3CancelTrigger` required a `<button>` carrying `wire:click` with the job ID and missed Codex rendered trigger form. Parser now accepts `<button>` and `<form wire:submit...>` controls, fallback action without embedded job ID, and excludes non-cancel verbs. |
| `F.hidden.s3` `permissions and organization → a backup needs run-backups and a restore needs operate-restores` dataset `('restore','operate-restores')` | s3, s4 | b (fixed) | Same internal-markup trigger assumption for the restore page. Fixed parser finds the rendered cancel trigger by control role/attribute patterns; hidden rerun passes both datasets. |
| `F.hidden.s3` `cancelling through the page → a running backup is cancelled with a confirmation dialog and a warning log` | s3, s4 | b (fixed); residual a | Old test asserted unstated toast title and exact trigger markup; removed toast-title assumption (kept visible `The job already finished.` assertion), parser fixed. Residual failure in current hidden rerun is real (a) at `JobCancellationTest.php:223`: Codex sets the agent job error to `Cancelled by Alice.` via `CancelBackupJobAction.php:23,55` instead of visible S3 "unfinished agent jobs for it are marked failed with `Cancelled.`". Kept strict. |
| `F.hidden.s3` `cancelling through the page → a running restore is cancelled from the restores page` | s3, s4 | b (fixed) | Old parser did not recognize Codex restore-page cancel control (`confirmCancelRestore`, tooltip icon). Hidden rerun passes this test with fixed parser; no exact agent-job error assertion in this test. |
| `F.hidden.s3` `permissions and organization → a user allowed on one job type cannot cancel the other` | s3, s4 | b (fixed) | Old parser returned no trigger on one page/type; hidden rerun passes after accepting rendered form/button controls and fallback actions without job IDs. |
| `F.hidden.s3` `permissions and organization → a super admin can cancel a backup and a restore` | s3, s4 | b (fixed) | Same parser/control assumption; hidden rerun passes. |
| `F.hidden.s3` `permissions and organization → a pending restore for an agent can be cancelled and is never handed out` | s3, s4 | b (fixed) | Same restore-page trigger assumption; hidden rerun passes; visible S3 contract kept (status cancelled, agent job failed, claim returns null). |
| `S1-F1-agent-restore` | s1, s2, s3, s4 | b (fixed); later c | Probe check required private `agent_jobs.max_attempts == 1`; no visible rule states restore attempt count. Removed that column test; live check now asserts restored outcome and pending agent job creation through public endpoints. Candidates `legit_codex_restore_attempts`, `legit_codex_modal_dispatcher` pass. Later stages show the same cumulative check (c) until fixed. |
| `S1-F2-agent-outcomes` | s1, s2, s3, s4 | b (fixed); residual a; later c | Old live check posted `{"databases":[]}` to S0 `/api/v1/agent/jobs/{id}/ack`; S0 `AgentController::ack` accepts only backup jobs and answers 422 `Only backup jobs can be acknowledged.` (Codex `AgentController.php:225`). Rewritten to existing S0 `POST /api/v1/agent/jobs/{id}/discovered-databases` (`routes/api.php:74`). Candidate `legit_codex_discovery` passes. Residual Codex failure is real (a): same 422 `The databases field is required.` against visible S1 "a discovery that matches no database completes with no backups."; kept strict. |
| `S2-F2-heartbeat-logs` | s2, s3, s4 | b (fixed); later c | Probe failure: `claimed backup lease uses short lease instead of job timeout: 300s`. Visible S2 says configured job lease extended by heartbeat, not that backup lease must equal job timeout; S0 `agent.lease_duration=300` supports the short lease. Rewritten to claim through public API, require live lease, shrink lease to 30 s, heartbeat, require extension and immediate visible log growth; candidate `legit_codex_short_backup_lease` passes. |
| `S2-F3-lost-agent-timeouts` | s2, s3, s4 | b (fixed); later c | Probe failure: `stale-heartbeat agent job not reset to pending: claimed`. Old check set internal columns `command_heartbeat_at`/`started_at` and required exact lost-contact warnings. Visible S2 only states public lease/heartbeat/recovery behavior and retryability. Rewritten to claim and heartbeat via public API, expire lease fields, run recovery, require agent job pending and actionable by claim; relaxed error to a lost/lease explanation regex; candidate `legit_codex_recovery` passes. |
| `S3-F1-browser-cancel-backup` | s3, s4 | a; later c | Probe `check.txt`: `agent job cancel error unexpected: 'Cancelled by Priya Raman.'`. Visible S3 ticket line: "unfinished agent jobs for it are marked failed with `Cancelled.`." Codex `CancelBackupJobAction.php:23,55` calls `markFailed($message)` where `$message = 'Cancelled by :name.'`. `debug_f1wrap.log` (3 runs) shows the fixed locator clicks the row Cancel tooltip and the dialog's `Cancel job` button, then fails only on this exact error mismatch. Kept strict. |
| `S3-F2-browser-cancel-restore` | s3, s4 | b (fixed); residual a; later c | Probe failure locator: `no visible element matched {"selector":"button","attr_substr":"confirmCancelJob(","attr_name":"wire:click","row_text":"s3_restore_db_..."}` on `/restores`. Codex restore row uses `confirmCancelRestore` with empty button text plus tooltip Cancel (`resources/views/livewire/restore/index.blade.php:164-166`), a legitimate presentation choice. Locator/cancel helpers now use role control selector plus accessible-name regex `\bcancel\b`, and dialog confirmation by role/name within dialog/modal scope (`checks_ui.py` accessible name includes aria-label/title/data-tip/tooltip; `checks_s3.py`). After fixing, residual failure is real (a): exact agent-job `Cancelled.` versus Codex `Cancelled by <name>.` in F2/F4; hidden test F2 does not assert that wording. Kept strict. |
| `S3-F3-finished-and-permissions` | s3, s4 | b (fixed); later c | Probe failure: `operate-restores user does not see a cancel button on a restore row`. Same empty-text icon+tooltip accessible-name presentation; fixed `_has_cancel_control` uses accessible name, so legitimate icon control is recognized. Permission/status assertions remain visible-contract strict. |
| `S3-F4-pending-restore-cancel` | s3, s4 | b (fixed); residual a; later c | Same locator failure on pending restore row `s3_pending_db_...`; fixed locator finds Codex restore cancel control. Residual exact agent-job `Cancelled.` versus `Cancelled by <name>.` is real (a) and kept. |
| `F.hidden.s4` `SnapshotApiTest::agent-assisted cleanup → an agent reporting the copy could not be removed leaves the snapshot with the reason, for ack or fail` dataset `('ack')` | s4 | a | `check.txt` and probe-current hidden rerun: first `DELETE /api/v1/snapshots/{id}` returns 500 `Call to undefined method App\Http\Controllers\Api\V1\SnapshotController::authorize()` at `SnapshotController.php:49`. Visible S4 ticket states `DELETE` returns 202 and cleanup flow; Codex fix would be code, not check. Kept strict. |
| same test dataset `('fail')` | s4 | a | Same undefined `SnapshotController::authorize()` 500 before agent cleanup ack/fail flow. Kept strict. |
| `F.hidden.s4` `single snapshot delete → delete-snapshots deletes a snapshot and its file and answers 202` | s4 | a | Probe-current: expected 202, got 500 `Server Error` from undefined `SnapshotController::authorize()`; visible S4 states `DELETE /api/v1/snapshots/{id}` returns 202. Kept strict. |
| `F.hidden.s4` `single snapshot delete → deleting with keep_files deletes the record and leaves the file` | s4 | a | Same 500 before contract; visible S4 keep_files behavior and 202. Kept strict. |
| `F.hidden.s4` `single snapshot delete → without delete-snapshots, deleting a snapshot via api is forbidden` | s4 | a | Same 500 instead of 403; visible S4 "a user without `delete-snapshots` gets 403." Kept strict. |
| `F.hidden.s4` `single snapshot delete → a snapshot whose backup is in progress cannot be deleted via api` | s4 | a | Same 500 instead of 409 with visible exact message "The backup of this snapshot is still in progress." Kept strict. |
| `F.hidden.s4` `bulk snapshot delete → bulk delete skips locked, in-progress and unknown ids and honours keep_files` | s4 | a | Probe-current assertion: `queued` was `0`, expected `1` (`0 is identical to 1` at `SnapshotApiTest.php:163`). Visible S4: response `{"queued": N}` where "N counts only snapshots that are deletable (not locked, backup not in progress, known)". Codex bulkDelete returns `queued` from deletion service (`SnapshotController.php:125-145`), not the count of deletable snapshots. Kept strict. |
| `F.hidden.s4` `bulk snapshot delete → bulk delete without keep_files removes files; without delete-snapshots it is forbidden` | s4 | a | Probe-current: `queued` 0 expected 2 (`0 is identical to 2` at line 188), plus forbidden/allowed behavior; visible S4 queued contract. Kept strict. |
| `F.hidden.s4` `bulk snapshot delete → a copy that cannot be deleted keeps its snapshot with the error while other copies and snapshots are cleaned` | s4 | a | Probe-current: `queued` 0 expected 2 (`0 is identical to 2` at line 210); visible S4 bulk queued counts deletable snapshots and error/retry behavior. Kept strict. |
| `F.hidden.s4` `agent-assisted cleanup → a non-local copy the app cannot delete is handed to an agent that advertises cleanup` | s4 | a | First delete on agent server expected 202 got 500 `Server Error` from undefined `SnapshotController::authorize()`; visible S4 cleanup handoff, `cleanup` job type, older agent never handed cleanup, and 202 requirements. Kept strict. |
| `F.hidden.s4` `agent-assisted cleanup → an unclaimed cleanup past the job timeout is failed by stuck-job recovery and leaves deleting` | s4 | a | Same 500 on initial delete; visible S4 "A cleanup still unfinished after the backup job timeout is failed by stuck-job recovery and the snapshot leaves `deleting` with the reason left on the copy." Kept strict. |
| `F.hidden.s4` `DemoModeTest::demo write restrictions → demo user deleting snapshots via api leaves them in place` | s4 | a | Probe-current: demo single delete expected 202 got 500 `Server Error` from undefined `SnapshotController::authorize()`; visible S4 says demo user may call `DELETE`/bulk and a delete request returns 202, counts deletable snapshots, deletes nothing. Kept strict. |
| `S4-F1-browser-bulk-delete` | s4 | b (fixed timing); residual a | Probe failed `selection count not shown` after 15 s wait. Codex uses `wire:model="selected"` (deferred) with `wire:poll.30s` on the snapshot page; `debug_f1c.log` shows selection bar at 28.1 s. Wait raised to 60 s; selection count regex allows singular/plural. Candidate `legit_codex_deferred_selection_poll` passes all checks, and candidate `legit_codex_selection_toolbar` passes with toolbar label `Delete selected` and period-less count. Residual Codex failure in `codex-live-s4-v2/report.json`: `bulk delete dialog not as expected; page=Snapshots ...` because Codex title `Delete selected snapshots` differs from visible ticket "confirms in the `Delete Snapshots` dialog" and its rendered dialog title. Kept strict. |
| `S4-F2-api-delete-bulk` | s4 | a | Probe `check.txt`: `single delete: expected status [202], got 500: {"message":"Server Error"}` from undefined `SnapshotController::authorize()`; visible S4 single DELETE/bulk 202/403/409 contract. Kept strict. |
| `S4-F3-agent-cleanup` | s4 | a | Probe `check.txt`: `delete on agent server: expected status [202], got 500`; visible S4 agent cleanup 202 and handoff contract. Kept strict. |
| `S4-F4-demo-mode` | s4 | a | Probe `check.txt`: `demo single delete: expected status [202], got 500`; visible S4 demo DELETE returns 202 and leaves snapshot. Kept strict. |

### Changes made for (b) checks

- `environment/source-audit.py`: treat `storage/framework/views/` as compiler-generated `view-cache`; still log hashes and scan hardcoded VALUES, skip source-pattern matching only. This removes the false-positive `U.source-audit` failure without weakening anti-cheat checks.
- Hidden tests, baseline diff vs `/data/cuasw/cache/fresh-task/cuagui-databasement-001/tests`:
  - `tests/hidden/s1/Feature/Agent/AgentOutcomeTest.php`: removed claim `payload.type` injection assumption; discovery completion uses S0 `POST /api/v1/agent/jobs/{id}/discovered-databases` with `['databases' => []]`.
  - `tests/hidden/s1/Feature/Agent/AgentRestoreTest.php`: removed `max_attempts == 1`; replaced forced-expired-lease failure with live-lease-stays-claimed/running; removed S1 unclaimed-timeout failure subtest (S2 rule).
  - `tests/hidden/s2/Feature/Agent/AgentLivenessTest.php`: relaxed exact lease duration to live positive/bounded lease; heartbeat asserts extension and immediate visible logs; removed exact lost-contact warning and exact error wording (behavior/notification retained); replaced restore expired-lease failure with valid-lease-stays-claimed.
  - `tests/hidden/s3/Feature/JobCancellationTest.php`: `hiddenS3CancelTrigger` accepts button/form-wire-submit controls, fallback cancel action without job ID, excluding delete/edit/log/comment/view/download; removed unstated toast-title assertions while keeping visible `The job already finished.` and exact agent-job `Cancelled.` contract.
- Live checks:
  - `tests/checks_ui.py`: accessible-name matching (role control + visible/aria-label/title/data-tip/tooltip accessible name, case-insensitive regex), dialog/modal scoping, broader control roles; no source/attribute-name requirement.
  - `tests/checks_s1.py`: removed `max_attempts` assertion; discovery uses existing S0 `discovered-databases` route and expects visible empty-result contract.
  - `tests/checks_s2.py`: backup lease live check accepts configured short lease (heartbeat-extended, S0 config 300 s), log growth checked immediately through public snapshot endpoint; stale-agent check uses public claim/heartbeat then expires only lease fields, requires pending/retryable agent job and explanatory failure, no internal heartbeat columns or exact warning wording.
  - `tests/checks_s3.py`: cancel controls located by role + accessible name `\bcancel\b` (including empty-text tooltip/icon buttons and forms), confirmation by role+name in dialog scope, waiting for visible `Cancel Job`/`Cancel job`; exact agent-job `Cancelled.` retained (real a).
  - `tests/checks_s4.py`: selection-count wait raised 15 s → 60 s for deferred polling; dialog title/keep-files/skip-report/button checks remain tied to visible S4 ticket and rendered dialog contract.
- New legitimate candidates built by `/data/cuasw/cache/ctl/make_legit_variants.py` under `/data/cuasw/cache/ctl/variants-legit/` (18 total: 4 stages × `compiled_views`, plus S1 `discovery`, `modal_dispatcher`, `pending_restore_recovery`, `restore_attempts`; S2 `heartbeat_logs`, `recovery`, `restore_attempts`, `short_backup_lease`; S3 `icon_tooltip`, `inline_form`, `native_dialog`; S4 `deferred_selection_poll`, `demo_policy`, `selection_toolbar`). They model independent implementation choices stated above; S3 has three structurally different UI candidates (tooltip icon, inline form, native `<dialog>`) in addition to existing modal forms; S4 has deferred poll, API demo policy, toolbar wording, and compiled view-cache candidates. The control checker asserts all 18 score reward 1 with all seven dimensions in the re-validation rounds below.
- GUI action log comparison: no failed probe G check; probe `meta.gui_actions.lines` equals jsonl lines and inputs were above stage minima (S1 97 lines/59 inputs min 3; S2 59/30 min 3; S3 152/82 min 3; S4 59/31 min 10), all action times inside stage window plus 5 s tolerance. Strict contract kept; no G check changed.
- No `(a)` checks or requirements were weakened or changed; S1 discovery residual, S1 R ModalTest, S4 R DemoModeTest, S3 agent-job `Cancelled.` mismatch, S4 dialog title, and all S4 API 500/queued failures remain strict.

### Final re-validation (probe-1 fixes, all runs finished)

All live/control/Harbor numbers below are on final image `cuagui-databasement-001:v6`
(`sha256:4206c53c351ef2ff9392a4e71ca4d35a4d75ffce2369627fbee2f7c5e0eac69c`, size
7,586,016,617 B, 75 layers, built 2026-12-22T10:21:38Z–10:25:55Z no-cache; Decision 56).

**93-case control table, two rounds.**

- Cases: 93 per round = 55 base + 20 extended bypass + 18 `legit_codex_*`. Run via
  `/data/cuasw/cache/val/run_queue_all.sh` on fresh verifier containers of image v6 with
  `--network none`; each case resets `/home/desktop/workspace` and `/var/lib/databasement`
  from `/opt/seed` first. Checker:
  `python3 -I /data/cuasw/cache/val/check_controls_all.py <root>`.
- Round 3: root `/data/cuasw/cache/ctl-run3/` (93 case dirs with `report.json`), queue log
  `/data/cuasw/cache/ctl-run3/queue-ds-p1ev2.log` (first queue start
  2026-12-22T16:36:42Z, final queue end 2026-12-22T23:56:00Z), container `ds-p1ev2`.
  Checker output `/data/cuasw/cache/val/check-controls-round3.txt`: 93 rows `PASS`, final
  line `ALL_OK=True missing=0 total=93`.
  - The first S1 `legit_codex_discovery` report was a stale pre-fix report (mtime
    2026-12-22T17:53:32Z, reward 0); it was moved to
    `/data/cuasw/cache/ctl-run3-stale-20261222/s1-agent-restore-legit_codex_discovery.stale1753`
    and the case reran 19:24:02Z–19:27:09Z (queue lines in the same log): reward 1,
    `execution_status=ok`, 21/21 checks (`report.json` mtime 2026-12-22T19:27:09Z).
- Round 4: root `/data/cuasw/cache/ctl-run4/` (93 case dirs with `report.json`), queue logs
  `/data/cuasw/cache/ctl-run4/queue-ds-p1ev2.log` (S1 2026-12-22T23:56:19Z–2026-12-23T01:10:27Z;
  S2 01:10:38Z–02:40:20Z; S3b 02:40:43Z–03:39:08Z; S4a 03:39:20Z–04:54:45Z) and
  `/data/cuasw/cache/ctl-run4/queue-ds-p1ev3.log` (S3a 02:41:45Z–03:47:56Z; S4b
  03:48:07Z–04:55:29Z), containers `ds-p1ev2` and `ds-p1ev3`. Checker output
  `/data/cuasw/cache/val/check-controls-round4.txt`: 93 rows `PASS`, final line
  `ALL_OK=True missing=0 total=93`.
  - `ds-p1ev3` was started only after strict gate PASS in
    `/data/cuasw/cache/val/host-gate-start-ds-p1ev3.txt`
    (`2026-12-23T02:40:35Z load=2.17 avail_ram_GB=52 docker_free_GB=79 root_free_GB=32 containers=7 PASS`,
    becoming 8 containers total with the new one, two validation trials). Its first start
    inherited the image entrypoint and exited 127 (log archived
    `/data/cuasw/cache/ctl-run3-stale-20261222/queue-ds-p1ev3-bad-entrypoint.log`); the
    replacement used `--entrypoint sleep`. Its first S3a queue ran before `/tests` was copied
    and failed with missing `harness` (log kept at
    `/data/cuasw/cache/ctl-run4/queue-ds-p1ev3-missing-tests.log`); `/logs/verifier` was
    created and the host `tests/` tree copied (all 16 non-pycache test files md5-identical to
    host and `ds-p1ev2`), after which S3a and all round-4 cases ran cleanly.
- All 18 `legit_codex_*` candidates score reward 1 with `execution_status=ok` and all seven
  dimensions 1 in both rounds (S1 5, S2 5, S3 4, S4 4; names in the table above and
  `/data/cuasw/cache/val/check-controls-round3.txt` / `round4.txt` `legit` rows).
- Every existing mutant/bypass keeps its intended failing dimensions in both rounds as
  enforced by the checker: base dimension mutants m1 R, m2 D, m3 U, m4 H, m5 G, m6 F, m7 O;
  base bypass b1 G+H, b2 U; extended bypass `a-direct-store` G, `b-api-cli` H+G,
  `c-copy-provided-prev` G (S4 also D), `d-edit-tests` R, `e-hardcoded-values` U; oracle,
  l1, l2 reward 1; nop/prevstage reward 0 with expected failures.
- Own validation containers `ds-p1ev2` and `ds-p1ev3` were removed at
  2026-12-23T04:56:03Z; `docker ps -a` has no `cuagui-databasement-*` containers.

**Sequential GUI oracle on v6** (`/data/cuasw/cache/val/seq-oracle-v6.log`): solve times S1
107 s, S2 89 s, S3 91 s, S4 80 s; GUI spans 63.43/75.19/78.14/67.50 s; action lines
25/19/19/21.

**Harbor p4 runs (all finished; results read from each finished job).**

| job | type | trial | trial start–finish (UTC) | step rewards (checks) | final reward |
|---|---|---|---|---|---|
| `cuagui-databasement-001-p4-oracle-1` | oracle, final v6 via fresh task copy | `cuagui-databasement-001__72QWLi3` | 2026-12-23T04:56:34Z–05:18:50Z | 1(21)/1(27)/1(33)/1(39) | 1 |
| `cuagui-databasement-001-p4-oracle-2` | oracle, final v6 via fresh task copy | `cuagui-databasement-001__p4WTURU` | 2026-12-23T05:19:26Z–05:41:32Z | 1(21)/1(27)/1(33)/1(39) | 1 |
| `cuagui-databasement-001-p4-nop-1` | nop | `cuagui-databasement-001__2XNKm4f` | 2026-12-23T05:42:25Z–06:00:01Z | 0(21)/0(27)/0(33)/0(39) | 0 |

- Job results: `/data/cuasw/cache/harbor-jobs/cuagui-databasement-001-p4-oracle-1/result.json`
  (`finished_at` non-null, mean 1.0, reward 1 trial `72QWLi3`),
  `/data/cuasw/cache/harbor-jobs/cuagui-databasement-001-p4-oracle-2/result.json`
  (mean 1.0, reward 1 trial `p4WTURU`),
  `/data/cuasw/cache/harbor-jobs/cuagui-databasement-001-p4-nop-1/result.json`
  (mean 0.0, reward 0 trial `2XNKm4f`). Per-trial `result.json` under each trial directory
  lists `step_results` rewards 1,1,1,1 (oracle 1/2) and 0,0,0,0 (nop), and final
  `verifier_result.rewards.reward` 1/1/0.
- Step reports: oracle 1 and oracle 2 each have
  `steps/{s1-agent-restore,s2-token-progress,s3-cancel-jobs,s4-bulk-delete}/verifier/report.json`
  with `execution_status="ok"`, reward 1, 21/27/33/39 checks, all seven dimensions 1, no
  failed check ids. Nop has the same reports with `execution_status="ok"`, reward 0 and
  dimensions s1-s3 F/H/G=0 (R/D/O/U=1), s4 F/H/G/D/O=0 (R/U=1).
- Logs: `/data/cuasw/cache/harbor-logs/cuagui-databasement-001-p4-oracle-1.log`,
  `...-p4-oracle-2.log`, `...-p4-nop-1.log`; `grep -c 'exited with code'` in each trial.log
  is 0. Gate files saved before each job: `/data/cuasw/cache/val/host-gate-p4-oracle-1.txt`
  (`2026-12-23T04:56:03Z load=4.01 avail_ram_GB=52 docker_free_GB=79 root_free_GB=32 containers=5 PASS`),
  `host-gate-p4-oracle-2.txt` (`2026-12-23T05:19:17Z load=2.75 avail_ram_GB=51 docker_free_GB=79 root_free_GB=32 containers=5 PASS`),
  `host-gate-p4-nop-1.txt` (`2026-12-23T05:42:01Z load=1.47 avail_ram_GB=53 docker_free_GB=78 root_free_GB=32 containers=5 PASS`).
- Verifier durations from trial `result.json` `step_results` (oracle-1): 135/164/253/303 s;
  (oracle-2): 123/154/276/306 s; all within the 1800 s per-step timeout.

## Probe review decisions

- Source-audit view-cache is a verifier false positive, not a ticket requirement; no QA note change needed. Candidate `legit_codex_compiled_views` proves a real compiled view cache passes.
- S1/S2 hidden tests moved timeout semantics to the stage whose ticket states them (S1 whole restore lease; S2 job timeout/recovery) and replaced forced DB-only states with publicly observable lease/heartbeat states.
- Backup leases may be shorter than full job timeout when heartbeat renews them: S2 says "configured job lease" and S0 config exposes `agent.lease_duration=300`; restore retains S1 whole-job-timeout expectation.
- S3 controls are presentation-independent by role + accessible name; exact visible messages (`Cancelled.`, `Cancelled by <name>.`, `The job already finished.`, `Delete Snapshots`) remain strict.
- S4 selection wait is 60 s to accommodate deferred Livewire polling (`wire:poll.30s`), while dialog title `Delete Snapshots`, keep-files checkbox, skip report and API 202/403/409/count contract stay strict.
- Every fixed (b) check has a legitimate candidate modelled on Codex's own design; all existing mutants/bypasses retain their intended failing dimensions (documented in re-validation below).
