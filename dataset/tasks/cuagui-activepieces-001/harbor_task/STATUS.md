# STATUS — cuagui-activepieces-001

Current phase: **P4 complete** (probe review codex-1 fixes + full re-validation, 2026-12-19); P0/P1/P2/P3 complete (gates below); `authoring/FINAL_DONE` written for the next Codex probe. Written 2026-12-17; updated 2026-12-19.

## Decisions

**D1 — Chain: the upstream "process in batches" feature (MIT part).** S0 is
`40fff16cad` (the parent of upstream PR #14892, 2026-11-10). The three stages are
composed from consecutive merged PRs of that one feature, so each stage builds on the
previous one:

| stage | upstream commits (PRs) | purpose |
|---|---|---|
| s1-import-batches | `a26406bc28` (#14892) + `eb9c43bbd0` (#14895) | the `PROCESS_IN_BATCHES` step type, its authoring operations and server-side validation, the picker entry and the settings panel |
| s2-batch-body | `ffdad1418a` (#14893) + `36074ae6bb` (#14894) + `6cf34dff4b` (#14896) | the engine executes a batch step (split, fan out child runs, barrier, summary); the batch body renders as a shaded canvas region; the run detail reads the batch summary |
| s3-batch-browser | `d514b7342c` (#14897) | browsing a batch step's children from the run detail panel: the `dispatchIndex` filter on the run list (server rule) and the child-run panel (UI), which revises S2's rule that in-batch steps resolve from the parent run |

Revised on 2026-12-17 after reading addendum v4 §2 plus addendum v2 §1/§2 and the P0 gate
(addendum v3 §4.1): every stage must touch UI, a server/engine rule and persisted data, and
meet the v4 §2 scope floor as raised by the operator on 2026-12-17 — more than 300 changed
source lines, at least 3 files, at least 2 layers. The first draft (S2 = #14893 alone,
S3 = canvas + vocabulary + bulk warning) had S2 as engine-only and S3 as web-only, so both
falsified the cross-layer gate. The revision moves the canvas region (#14894) and the run
vocabulary (#14896) into S2, where they are the UI half of "the batches run and I can see
what each batch did", and makes S3 #14897 alone, which is web + `server/api` and changes the
persisted run rows it lists. `#14898` (bulk-action warning) was dropped: its commit is based
on #14897's files, so including it would either force a fourth stage or fold #14897's feature
into S3 without a ticket. It is recorded as rejected material for H5 traps.

Alternative rejected — **tables chain** (#14157 column drag-and-drop, #14318 CSV export,
#14768 date column, #17423 live updates): clean cross-layer data, but no flow-canvas work,
and the task brief requires at least two stages of real canvas work. Rejected — **folders
chain** (#13080/#15420): no canvas, thin server rule. Rejected — **flow publish/version
fixes** (#18212/#17553/#18013): each PR is far below the 200-line scope floor and two are
UI-only.

**D2 — Runtime: one container, one app user (measured at P0).** The image runs the MIT
community build as system user `app` (uid 10004): PGlite (`AP_DB_TYPE=PGLITE`, data under
`/var/lib/activepieces/config`, mode 0700, owned by `app`) as the lightest supported
database; `redis-server` inside the container on `127.0.0.1:16379` with
`AP_REDIS_TYPE=STANDALONE`; the API serving the built web bundle (`dist/packages/web`) on
`http://127.0.0.1:8080`, plus a worker process; `AP_PIECES_SYNC_MODE=NONE` with
`AP_DEV_PIECES=store,webhook` (pieces loaded from the built tree); `AP_EDITION=ce`;
`AP_EXECUTION_MODE=UNSANDBOXED` with `AP_DENO_PATH` at `node_modules/.bun/deno@2.9.3/...`
propagated through `AP_SANDBOX_PROPAGATED_ENV_VARS`. The instance secrets
(`AP_JWT_SECRET`, `AP_ENCRYPTION_KEY`, `AP_WORKER_TOKEN`) live root-only in
`/etc/activepieces/app.env` (0600) and are injected by `appctl`. This exact configuration
was run live at P0 for the cross-stage proof (§Measurements), and the initial
`AP_QUEUE_MODE=MEMORY` / `/app/data` draft is superseded.

**D3 — License boundary.** Every stage stays inside the MIT part of the repository:
`packages/core`, `packages/server/{api,engine,utils,sandbox,worker}`, `packages/web`,
`packages/pieces`. `packages/ee` (separate proprietary LICENSE) is never modified and its
code is not used. The chain commits' only file under `packages/server/api/src/app/ee/` is
`clean-flow-state.ts`; if the stage's patch is kept, it touches only a flow-state helper in
the MIT `api` package, not `packages/ee`. Verified by `git diff --name-only` in P0.

**D4 — Canonical forms.** Flow definition JSON compared structurally (step types and
connections; ids and positions ignored) read from the app's own API at S0
(`GET /api/v1/flows/:id` / flow version), run outputs from the run API, webhook responses.
Canvas checks use role + accessible name plus the run history, never coordinates alone.

**D5 — Persona.** Dana Whitfield, operations lead at a small print-and-delivery shop.
The tickets are her support-ticket messages; the flows live only in the app.

**D6 — GUI checks assert what the tickets state, not the reference's wording (P0 gate).**
The first draft of the S1/S2/S3 Playwright checks asserted the reference build's exact
sentences ("List to process", "Items per Batch", "Split 7 items, 3 each", "Reading Batch 2
of 3", "items 4–6", "async") and the internal `signals` array. Addendum v3 §3.1 and §3.7
make such checks unfair: an independent implementation would fail them. Decision: every GUI
check now asserts a *state* the ticket states — the step names from the provided file, the
delivered size as the value in any input of the step's panel, the batch rows named `Batch N`,
the child's own `45` — and the unknown-filter check also accepts a 4xx. Alternative kept in
mind: listing those strings as stated contracts in the QA note; rejected because it would
put reference wording into the agent's instructions and narrow the task. FAIRNESS §2/§4
record the rule and the per-check alternatives.

**D7 — Fixed clock for seeded data (addendum v4 §1).** Seed timestamps come from the
constant `2026-10-01T09:00:00Z`; the provided Downloads files get the fixed mtime
`2026-10-01T08:30:00Z` (epoch 1790843400) instead of `time.time() - 3 days`. No ticket,
check or oracle reads the wall clock; the remaining `time` calls are log timestamps and
operational timeouts, listed in `authoring/CLOCK.md` before FINAL_DONE.

**D8 — The boot chown guard (measured).** `entrypoint.sh` used to `chown -R app:app
/var/lib/activepieces/build` on every boot. The tree is 3.7 GB of hardlinked packages; on
a loaded host that walk took 6+ minutes and held the app start (first answer 435 s). The
image and every `appctl restart` already leave the top-level tree `app:app` (checked in a
live container), so the chown is now conditional on `stat -c %U:%G` reporting anything
else. It remains a safety net for a foreign-owned tree and runs in under a second when the
owner is right. This changes the image; the P3 `--no-cache` rebuild bakes it in.

**D9 — Boot sign-in must not wait for a form the profile no longer needs.** The browser
profile is baked into the image with a session token (Chromium localStorage `token`). The
token expires seven days after it was minted, so the entrypoint re-signs the profile at
every boot; the old `preset_browser.py` always waited for `input#email`, which never
appears when the baked token is still valid, so boot sign-in timed out after 60 s and the
session fell back to the image profile. The same file is used at build time and at boot:
it now loads `/automations` first and only fills the form when that redirects to
`/sign-in`. The instance's JWT secret is fixed in the image, so the refreshed token then
survives `appctl restart`.

**D10 — Chords go to the gateway as separate keys.** `gui.py press` takes a *list* of
keys and joins them with `+` for xdotool (`press ctrl l` → `xdotool key ctrl+l`); a single
argument containing a space is rejected (`unsupported key 'ctrl l'`). The `key()` helper in
the deliveries and GUI variants now expands its chord argument into separate words, so
`key "ctrl a"` works and still goes through the logged gateway.

**D11 — The native file chooser is driven by mouse only (measured).** The chooser window
is 1124x822 on the 1280x800 screen, so its `Open` button is clipped to its top edge at
y≈788. In this GTK dialog the location bar (`ctrl+l` + path + Enter) closes the chooser
without returning a file, for a file path and for a directory alike, and Enter after
selecting a folder also closes it without navigating. What does work, reproducibly:
`Home` in the sidebar → **double-click** the `Downloads` row (the double click both
enters the folder and selects its first row) → single-click the wanted file row → click
the visible sliver of `Open` at (1075,792). The deliveries use exactly this order, with the
stray first-row selection overwritten by the file row click.

## Rejected/alternative decisions to revisit

- Three stages, not four: the batch feature has no fourth behaviour that reaches the
  200-line scope floor without padding. The v4 chain-shape requirement (three stages) is met.
- The upstream fan-out executor (barrier/waitpoints) is the S2 reference; if it cannot be
  made to run in the single-container PGlite setup, the reference is adapted to inline
  batch execution with the same observable contract (the ticket states the contract, not
  the mechanism).

## Measurements (P0)

Every number carries the command or log path that produced it. Logs live under
`/data/cuasw/cache/ap-run/` (our own directory; `/data/cuasw/cache` is shared with other
builders).

**Host rule checks.** Before every container batch: load < 24, MemAvailable ≥ 20 GiB,
`/data` ≥ 40 GiB free, `/` ≥ 5 GiB free (`uptime`, `/proc/meminfo`, `df -BG`). Recorded in
`authoring/P0_GATE.md`. No container-count gate is used (addendum v3 host update).

**Repository size (S0).** 2,045,936 source lines in 22,073 files (command in DESIGN §2).
Clears the 80k floor.

**Per-stage source diff vs the previous tag** (tests/docs excluded): S1 29 files +814/−23;
S2 22 files +1107/−65; S3 14 files +1134/−84 (commands in `authoring/chain.json` notes and
DESIGN §2). All stages touch ≥2 package layers.

**Offline build** (`bunx turbo run build --filter=api --filter=web --filter=worker
--filter=@activepieces/engine`, PATH with node 24.24.0 and bun 1.4.4, no network):

| stage | result | time | log |
|---|---|---:|---|
| S0 | 20 successful / 20 | 46.227 s | `/data/cuasw/cache/s0-live-build.log` |
| S1 | 20 successful / 20 | 49.092 s | `/data/cuasw/cache/s1-live-build.log` |
| S2 | 20 successful / 20 | 46.869 s | `/data/cuasw/cache/s2-live-build.log` |
| S3 | 20 successful / 20 | 58.999 s | `/data/cuasw/cache/s3-live-build.log` (this run had to wait ~14 min for the shared heavy-build lock; the 59 s is the build itself) |

**Tests** (`bunx vitest run` in each package; api uses `vitest run test/unit`):

| stage | engine | core/execution | web | api | log |
|---|---|---|---|---|---|
| S0 | 678 pass / 50 files | 189 pass / 19 | 1706 pass / 190 | 1685 pass, 3 skip, 2 failed files (147/149) | `/data/cuasw/cache/ap-run/sw-s0-tests.txt` |
| S2 | 713 pass / 51 files | 206 pass / 20 | 1790 pass / 196 | 1685 pass, 3 skip, 2 failed files | `/data/cuasw/cache/s2-tests.txt`, `s2-web-tests.txt` |
| S3 | 713 / 51 | 206 / 20 | 1806 / 200 | 1685 pass, 3 skip, 2 failed files | `/data/cuasw/cache/s3-tests.txt` |

The two api failed files are `test/unit/app/helper/system-jobs/remove-deprecated-jobs.test.ts`
and `test/unit/app/workers/job-queue/active-invariant.test.ts`; they fail identically on S0
(exit 1, 241 s) and are untouched by the chain. S0 also confirms every other suite green.

The R gate does not run whole directories: it runs the S0 file list in
`steps/*/tests/s0-tests.json` (49 engine / 19 core / 181 web / 147 api), overlaid from
`tests/hidden/` (S0 copies of the `test/` trees). The list excludes the 2 api files above, the
3 S0 files the reference legitimately rewrites (`engine/test/operations/flow-operation-invariants`
and `web/test/.../flow-canvas-utils`, `web/test/.../step-utils`), and the 10 colocated
`src/**/*.test.ts(x)` files the hidden overlay cannot restore (1 engine, 9 web — no `src/`
tests are in the list). The exact list counts are measured on S0 in
`/data/cuasw/cache/ap-run/s0-subset-*.log` and filled into EXPECT. Note: vitest 5 rejects
`--reporter=basic` ("Failed to load url basic"), so the gate was corrected to the default
reporter before any container run.

**Live cross-stage proof (each stage on the previous stage's PGlite data).**
`/data/cuasw/cache/ap-run/stage_probe.py` with evidence in
`/data/cuasw/cache/ap-run/evidence/`:

- S0: webhook→code flow runs (21→42); importing the batch flow strips the unknown step
  (`s0-batch-import.json`).
- S1 on the S0 database: the imported flow keeps `PROCESS_IN_BATCHES` (valid true); batch
  size 0 rejected, 3 accepted; running fails with
  `Executor not found for action type: PROCESS_IN_BATCHES` (`s1-batch.json`).
- S2 on the S1 database: the S1-authored flow runs through the barrier — summary
  `{totalItems:7, batchSize:3, total:3, succeeded:3}`, three children with
  `dispatchIndex` 0,1,2 and body outputs `{count:3,sum:6}`, `{count:3,sum:15}`,
  `{count:1,sum:7}`, after-step reads the summary (`s2-batch.json`, `s2-children.json`).
- S3 on the S2 database: `GET /flow-runs?parentWaitpointId=…` returns the 3 children;
  adding `dispatchIndex=0/1/2` returns exactly 1 child each, the matching one
  (`s3-dispatch-filter.json`). Counter-evidence for the stage change: at `sw-s2` the
  run-list DTO has no `dispatchIndex` field (only `parentWaitpointId`), verified with
  `git show sw-s2:packages/core/execution/src/lib/flow-run/dto/list-flow-runs-request.ts`.

**Not yet measured.** Image size, GUI delivery times per stage, verifier runtime under
`--network none`. These are P1/P2/P3 items and are labelled unmeasured in DESIGN §10.

**P0 gate.** `authoring/P0_GATE.md` was written and run at the end of P0: all ten items of
addendum v3 §4 pass (item 10 by the permitted "reason it cannot + how the verifier avoids
network" route, with the `--network none` proof scheduled for P2), and the five failures it
found (S1 page-1 cause, exact-string GUI checks, the `signals` assertion, the unknown-filter
strictness, the wall-clock mtime) are fixed. The S0 test-count row of the R gate stays open
until the queued job finishes; it is the only pending P0 number.

**P1 started 05:02Z.** Host numbers at 05:01Z: load 18.65 (< 24), MemAvailable 49 GiB (≥ 20),
`/data` 372 GiB free (≥ 40), `/` 33 GiB free (≥ 5) — all pass. `docker build` of
`environment/Dockerfile` was started in the background under
`flock /data/cuasw/cache/heavy-build.lock`, tagged `cuagui-activepieces-001:p1`, log
`/data/cuasw/cache/ap-run/p1-build.log`. It queues behind the P0 S0/S1 test job on the same
lock (one heavy build at a time).

Before the build, the workspace fixture was reset to the pristine S0 tree. The `environment/workspace`
copy had accumulated runtime pollution from the P0 live probes: `cache/` (54 MB, Activepieces'
code cache with the test flows' compiled code), 45 `dist/` build outputs, 21 `.turbo` logs and 810
`bun install` package trees. All were removed and the tree was restored from
`git archive sw-s0` (`/data/cuasw/cache/s0-export`); a checksum comparison now reports zero
content/type/size differences against S0 for all 36,001 tracked files (symlinks included). The only
additions are the task's own `ACCESS.md` and the generated `.husky/_` two-file shim that `bun install`
creates. Reason: v4's pristine-start evidence and the source audit must see the fixture the agent
starts from, not our test residue.

Also written this session: `task.toml` (schema 1.4, three steps, collect hooks, artifact excludes —
`./cache` anchored because `packages/server/sandbox/src/lib/cache/` is source; `dist` unanchored
because S0 tracks no path named `dist`), the three stage `instruction.md` QA notes (≤20 lines,
stating C1–C11, the R sentence verbatim in each), and `steps/<stage>/solution/files/` (41/37/27
changed files exported from the chain branches; `solve.sh` copies them and restarts the app, then
runs `after.sh` for the GUI delivery, which is authored at P2 from the live screen). No stage adds a
dependency — the only manifest change is the repo-required version bump of
`packages/core/execution`, so the offline preinstalled `node_modules` stays sufficient.


**P1 build #1 failed at the seed (05:44Z).** The build reached the seed RUN (`stage-2 19/33`) and
failed 1 s after the app answered:
`app answered after 719s (build included)` → `signed up …` → `create Order intake failed: 503
{"error":"Service Unavailable","message":"Service Unavailable","statusCode":503}`
(`/data/cuasw/cache/ap-run/p1-build.log:356-360`). That exact body is Fastify 5's
"server is closing" load-shed response (`node_modules/.bun/fastify@5.12.5/…/lib/route.js:498`),
so the API was in graceful shutdown when the seed created the first flow; the API only shuts down
on SIGINT/SIGTERM (`packages/server/api/src/main.ts:69-75`), and the only sender in the image is
`ap_serve.sh`, whose old tail was `wait "$WORKER"; kill "$API"`: when the worker process exits, the
API is taken down with it. The worker's own boot requires `AP_WORKER_TOKEN`
(`packages/server/worker/src/lib/main.ts:8`, set in `/etc/activepieces/app.env` and merged by
`appctl.app_env()`) and logs `Worker crashed` if it dies. The app log was not captured because the
RUN failed, so the exact worker exit reason is unproven.

Checked and ruled out as the cause: running the same S0 worker binary as uid 10004 (the `app` user)
against the live P0 API on the host stays up (45 s, connects, starts 5 poll loops, exit only via
the test's `timeout`) — so the uid, the token and the build tree are not inherently fatal.

Decision (recorded per the brief's autonomy rule): treat it as a startup race and remove the
failure mode instead of guessing at one cause —
1. `ap_serve.sh` now supervises the worker: if the worker exits while the API is up it is restarted
   (logged in `$STATE/run/worker-restarts.log`) instead of killing the API; the API is still never
   auto-restarted, and the whole group still dies with the supervisor/appctl.
2. `run_seed.sh` now waits for a 20 s stability window (API answers 200 and a worker process is
   alive) before writing anything; on failure it strips the (still empty) database, restarts the
   supervisor and retries up to 3 times. The seed itself is retried the same way from a clean
   instance, and every failure path dumps the tail of `/var/log/activepieces/app.log` and the worker
   restart log to the build output, so a second failure is diagnosable from the build log alone.
A debug image without the seed RUN (`/data/cuasw/cache/ap-run/Dockerfile.dbg`, tag `ap-debug:dbg`)
is built as a fallback for live in-container reproduction. Build #2 is queued now with the same tag
and log; it reuses every pre-seed layer and re-runs only the seed RUN.

**D8 — The provided batch file's body counts boxes, not orders (2026-12-17, during P1).** Reviewing the
S2 checks against the seeded template showed that the provided file's body code already returned
`{ label: 'WS-7Q4K', count, total }`; S2's g1 (`"count" in code and "reduce"|"total"`) and g2 (each child
body output must carry `count`, [5, 2]) would pass with no work at all, and the S2 ticket's follow-up
("Count the orders, not the boxes") would correct something already correct. Decision: the seeded file's
body code becomes the one the follow-up corrects —
`const boxes = orders.length; return { label: 'WS-7Q4K', boxes };` — while its input stays
`{{step_1['output']['items']}}` (S1's g1 and f1 only require the step type, the body step and the
WS-7Q4K token, so S1 still passes on the file). The S2 delivery then has to rewrite the body step's code
in the canvas (Monaco) to count the order lines and their copy counts, which is a real GUI edit and the
ticket's stated correction. The S2 page-1 sentence "Please add the body step from the whiteboard" becomes
"Please fix the body step from the whiteboard" for the same reason. Both changes need one more image
build (seed RUN + ticket render). Alternatives kept: leaving the file as it was (rejected: the S2
correction would be a no-op and the delivered checks would pass without canvas work); dropping the
follow-up (rejected: it is the stage's stated rule and the whiteboard's target semantics). The image built
before this decision is used only to author the GUI deliveries and to run the P1 probe; every control and
Harbor run uses the rebuilt image.

**D9 — AP_WORKER_TOKEN must be a JWT signed with AP_JWT_SECRET (2026-12-17, during P1).** Build #2 failed
in the seed's stability window on all three attempts: the worker started, logged
`Socket.IO connection error` → `Authentication error`, exited **0** ~1-3 s later, and the supervisor
restarted it in a loop (`/data/cuasw/cache/ap-run/p1-build.log:111-113, 172-180, 243-250`). Diagnosis:
the API authenticates a worker's socket in `app/server.ts:60-64` → `websockets.service.ts:37-39` →
`access-token-manager.ts:57` (`jwtUtils.decodeAndVerify`, HS256, issuer `activepieces`), while the image
wrote a 24-byte random hex string as `AP_WORKER_TOKEN`. socket.io-client does not reconnect after a
namespace-middleware rejection (`connect_error`), and with no handles left node exits normally — hence exit
code 0 and the restart loop. The repo's own `docker-entrypoint.sh:12-27` mints this token with jsonwebtoken
(`{id, type:'WORKER'}`, `expiresIn:'100y'`, `issuer:'activepieces'`, HS256). Decision: the secrets layer now
mints the same JWT with `node -e` + `crypto` (no dependency; verified on the host that the hand-built token
passes `jsonwebtoken.verify(token, secret, {algorithms:['HS256'], issuer:'activepieces'})`). The worker
supervision from build #1 stays (it turned a silent API kill into this observable loop). This is a defect of
the image, not of the chain: S0's API is unchanged.

**P1 build #2 failed (22:33Z).** Same RUN as #1 (`stage-2 19/33`), now failing in the stability gate after
`app answered after 807s`: the worker never stayed alive (D9). The failure dumps made it diagnosable from the
build log alone, as intended. Also this session: `/usr/local/bin/sh` is a bash shim (Debian dash's
`command -v node npm` prints only the first operand; the operator's literal check needs two paths), and the
D8 edits (seed body, S2 page-1 wording) are in. Build #3 is queued when the host load gate passes
(< 24; it was 37.90 at 06:36Z, so the batch is waiting, not running).

**D10 — The build tree must contain the dev pieces' `dist` (2026-12-17, during P1).** Build #3's seed failed all
three attempts at the first publish: `publish Order intake failed: 404 ENTITY_NOT_FOUND piece_trigger
catch_webhook / Trigger not found for piece @activepieces/piece-webhook@0.1.43`
(`/data/cuasw/cache/ap-run/p1-build-3.log:121,188,255`). Not a race and not a version mismatch: the piece is
loaded from `packages/pieces/core/webhook/dist` (`piece-cache-utils.ts:43` → `file-pieces-utils.ts:loadDistPiecesMetadata`,
which scans every `packages/pieces/**/dist`), the API only builds dev pieces when their source *changes*
(`dev-piece-watcher.ts:startDevPieceWatcher`, `ignoreInitial: true`), and `appctl.build()` recreates the build
tree from the workspace with `./dist` excluded while the seed build filtered only api/web/worker/engine. The
workspace fixture has no `packages/pieces/**/dist`, so the registry had no webhook piece at all and
`findExactVersion` returned nothing — the error message is the same one a missing trigger produces. (The P0
live probes had passed only because that workspace copy still carried the dist folders of earlier full builds;
they were removed when the fixture was restored to S0.) Decision: `appctl.build()` now passes
`--filter=@activepieces/piece-webhook --filter=@activepieces/piece-store` (the two names in `AP_DEV_PIECES`)
and fails the build with a named message if either piece's `dist/package.json` or `dist/src/index.js` is
missing, so a broken piece build surfaces at build time instead of as a 404 at seed time. Rejected: shipping
prebuilt `dist` folders inside the workspace fixture (the app would silently run stale piece code, and the
fixture would stop being the S0 source tree) and adding the pieces to `AP_DEV_PIECES` only at seed time (the
agent's own `appctl restart` would lose them again).

**D11 — The verifier's build must build the dev pieces too (2026-12-17, during P1).** D10's fix lives in
`appctl`, but the verifier never uses appctl: `harness.Server.build()` copies the submitted tree and runs
`bunx turbo run build --filter=api --filter=web --filter=worker --filter=@activepieces/engine` itself
(`steps/*/tests/harness.py`), with the same `dist` exclusion. Without a matching change the verifier's own
instance would have no webhook piece either, and every F/G check that publishes or calls a webhook flow would
fail for a reason unrelated to the agent's work. Decision: the shared harness now passes the two
`--filter=@activepieces/piece-*` flags and runs `piece_dists_missing(self.root)` after the build, failing
with a named message; the same file (md5 `e9b612f9407eca9bc91a87b6c4fe69d3`) is copied to all three stages
because the build path is shared. This also keeps the verifier's build equal to the instance the user runs.

**D12 — The S2 ticket no longer asks the agent to run the flow (2026-12-17, while build #4 was queued).** The
ticket said "Please fix the body step from the whiteboard, run the flow once, and make the run page show the
summary." That step cannot be run from the app's own canvas: the seeded flow's trigger is a `catch_webhook`
trigger without sample data, `test-flow-widget.tsx` disables the run button for exactly that case
(`disable={!triggerHasSampleData && !isManualTrigger}`), and the app window has no address bar, so the
webhook id is not reachable from the desktop either. A request the reference cannot carry out through the
GUI would be a fairness defect, so the sentence now reads "Please fix the body step from the whiteboard and
make the run page show the summary; I'll send the next orders through to watch it." — which is also exactly
what the verifier does (`g2_delivered_run` posts the webhook itself and then opens that run). Rejected: adding
sample data to the seeded trigger (it would change the flow the import file carries and let "Test Flow" run
the flow with data the ticket never describes), and keeping the sentence (an unachievable instruction).
This edit is inside `ticket-src/render.py`, which is rendered at image build, so it is picked up by build #4
(queued, not started, when it was made).

**D13 — Waiting for the shared heavy-build lock is not a host-gate breach (2026-12-17, P1).** Addendum v3 §2
asks for the load/RAM/disk gate "before the first container of a batch". Build #4 passed it at launch
(load 22.29, 52G RAM available, `/data` 306G, `/` 32G free) and then waited in `flock
/data/cuasw/cache/heavy-build.lock` behind two other builders' builds (baserow `Dockerfile.seedenv`, memos
`--no-cache` final), with load climbing to 24-30 because of those builds. Interpretation recorded here: the
gate is a launch-time condition, the shared lock is what serialises the heavy work (so this build adds no
load of its own while it waits), and an in-lock gate would stall every queued builder — a relaunch would
also lose our queue position and gain nothing. Nothing of ours is running while it waits (no image, no
container).

**D14 — The reference deliveries do not create a run; the verifier does (2026-12-17, P2 design).** Each
stage's run-level check (`g2`) posts the webhook itself with the fixed order list and opens that run, so the
deliveries only import/edit/publish through the canvas. Also fixed by this decision: the deliveries navigate
the way the user does — no `ctrl+l` URL entry (the Chromium `--app` window has no omnibox, and the old
`common.sh` would have typed into the page), instead a reload after the instance restart and clicks on the
app's own controls (Automations list, Import menu, canvas steps, Publish). Each delivery is self-contained
(it does not assume what the previous step left open) and has to leave >= 25 GUI actions with at least one
mouse action for its own step (`g2_gui_activity` counts the step's slice only, not the earlier steps').

**D15 — S1's canvas check no longer asks for the step inside the batch (2026-12-17, P2 design).** The S1 check
`g3_canvas` waited for both "Prepare one batch of labels" (the batch body) and "Note the batch result" (the
step after the batch) to be on the canvas. At S1 the canvas cannot draw the body: `buildFlowGraph` builds a
child graph only for `LOOP_ON_ITEMS`, branched actions and continue-on-failure branches
(`packages/web/src/app/builder/flow-canvas/utils/flow-canvas-utils.ts`, `step.type ===
FlowActionType.LOOP_ON_ITEMS`), and the batch step's body region is one of the S2 files
(`flow-canvas-utils.ts` + `nodes/batch-region-node.tsx` are in `steps/s2-batch-body/solution/files/`, not in
S1's). A S1 verifier runs against the S1 submission only, so requiring the body there would fail the
reference. Decision: `g3_canvas` now waits for "Note the batch result" (a `nextAction`, always drawn), clicks
the batch step, and requires its settings to open; the body-on-canvas requirement stays where the feature
lands, `s2-batch-body/tests/checks_ui.py::g4_canvas_body`. The S2 ticket's first paragraph was corrected in
the same spirit: it said the body "is drawn like an ordinary step" on the S1 canvas, which is false (the body
is not drawn at all); it now reads "On the canvas I only see the batch step itself; the step inside the batch
isn't drawn at all.", which is what Dana would actually see and what S2 then fixes.

**D16 — A stage's verifier carries the earlier stages' feature checks (2026-12-17, P2 design).** The brief
asks the stage-k verifier to check S1..Sk; the first drafts only checked stage k's own feature plus the
shared data/isolation/handover checks. Decision: `steps/s2-batch-body/tests/plan.py` imports a byte-identical
copy of S1's `checks_api.py` (`tests/checks_s1.py`) and runs `s1.f1-import-roundtrip`, `s1.f2-validation`,
`s1.f3-update-action`, `s1.f4-export-roundtrip`; `steps/s3-batch-browser/tests/plan.py` imports
`checks_s1.py` and `checks_s2.py` (S2's `checks_api.py`) and runs those four plus the five `s2.f*` execution
checks before its own `f*`. Only API-level F checks are carried: they run against verifier-owned flows on the
already started instance, so they add no browser work and no build. Deliberately not carried: S1's
`g1-delivered-flow` and `g4-settings` (they pin batch size 5, which S3's follow-up revises to 3 — carrying
them would make the S3 reference fail its own earlier check) and S1's `g3-canvas` (it is the S1 product's
canvas state, checked where the feature lands; S3 does not ask for it). This gives the previous-stage-nop
control its intended signature: at S2/S3 the earlier F checks pass while the new stage's F checks fail.

**D17 — S2's corrected body keeps the label the ticket's return shape names (2026-12-17, P2 design).**
Reviewing the ticket against the reference delivery found a contract mismatch: the whiteboard
(`ticket-src/render.py::s2_whiteboard`) says the body returns `{ count, total, label }` and the provided
file's body returns `{ label: 'WS-7Q4K', boxes }`, but the reference `after.sh` replaced the code with
`return { count: orders.length, total: reduce(...) }` — it silently dropped the label (and the token) while
still passing every check, because nothing asserted it. Decision: the reference code and every copy of it that
delivers the same body (the two S2 GUI alternatives, the bypass API deliveries for s1/s2/s3) now return
`label: 'WS-7Q4K'` too, and the S2 verifier asserts the ticket's stated shape twice: `g1-delivered-structure`
requires the delivered code to mention `label`, and `g2-delivered-run` requires each child's own body output
to carry a non-empty `label`. The exact value is not pinned in the run check (the ticket states the key in the
return shape, not the value; pinning would over-constrain a legitimate rewrite), and S3 does not re-check it:
the label is S2's stated contract, checked by S2's verifier on the handover that S3 inherits, while S3's own
ticket only revises the batch size.

**D18 — The GUI activity floor is 15 gateway calls per stage, not 25 (2026-12-17, P2 design).** The three
reference deliveries make 28 (S1) / 19 (S2) / 17 (S3) `gui.py` calls, and the verifier's slice is the step's
own log window. A floor of 25 therefore only clears S1 and would fail the S2 and S3 reference deliverables
themselves (and any legitimate alternative that takes a shorter route through the app). Addendum v4 §3 asks
for at least 10 GUI actions or a written reason; 40-common asks that how-checks not overfit the oracle's
`after.sh`. Decision: `MIN_GUI_ACTIONS = 15` in all three `plan.py` files, with the existing `>= 5` clicks
and at-least-one keyboard action kept, so a delivery that never touches the app (the bypass/API controls
leave 0) still fails, while shorter legitimate paths pass. The exact per-delivery counts are recorded from
the P2 control runs and reported in FINAL_DONE's GUI-share table.

**D19 — The browser session is minted at every boot, not only at image build (2026-12-17, P1).** A review of
the app's session lifetime (`server/api/src/app/authentication/lib/access-token-manager.ts`) shows the access
token expires after 7 days; a profile baked into the image would therefore be signed out for any evaluation
more than a week after the build, which is both a wall-clock dependency (addendum v4 §1) and a broken
desktop. The image still ships a signed-in profile (built by `preset_browser.py`), and now the entrypoint
runs the same script at every container start before it opens the app window: it waits for the app, signs
Dana in as the gui profile, verifies the token in localStorage and that `/automations` is served, chowns the
profile back to gui and then starts `session.sh`. The instance's JWT secret is fixed in the image, so the
boot token survives `appctl restart` and the rebuilt install. This also matches cont-common gate item 8
("the browser session is created at container start"). Build #5 was stopped in the shared build lock before
it started, so no build was wasted; the new content goes into the next build.

**D20 — Scope floor measured now, from the chain branches (2026-12-17, P1).** Addendum v4 §2, as raised by
the operator on 2026-12-17, wants every stage's reference change to be **more than 300** changed source
lines (added plus removed; tests, generated files, lock files, documentation and data excluded) in at least
3 files across at least 2 layers, measured with `git diff --numstat` against the previous stage. Raw upstream
PR diffs (specs and tests included, as the upstream commits ship them), measured in
`/data/cuasw/upstream/activepieces`:

| stage | files | added | deleted | layers touched |
| --- | --- | --- | --- | --- |
| s1 | 41 | 2023 | 28 | core/execution, server/api, web, brain |
| s2 | 37 | 3749 | 90 | core/execution, server/engine+api, web, brain |
| s3 | 27 | 2117 | 95 | server/api, web, docs, brain |

Re-measured source only, on the cumulative trees built in `/data/cuasw/cache/ap-scope` with
`git diff --no-index --numstat` and docs/tests/lock files excluded:

| stage | files | changed lines (src only) |
| --- | --- | --- |
| s1 | 29 | 837 |
| s2 | 22 | 1172 raw 1601 − 429 lines of `brain/*.md` |
| s3 | 14 | 1218 raw 1360 − 139 lines of docs |

All three clear the raised floor with no padding; the counts are the upstream PR diffs themselves. The full
per-directory breakdown and commands are in `authoring/work/scope.txt` and `/data/cuasw/cache/ap-scope/`.

**D21 — The verifier now enforces the gateway activity window on the delivered row (2026-12-17, P2).**
cont-common gate item 7 asks that "changed rows' `updated_at` fall inside a gateway activity window"; the
three `plan.py` files lacked it. Each stage now has a `g6-delivery-window` check (dimension G) that reads
the timestamps of the step's `handover/gui-actions.jsonl` slice, builds the window `[first-10 s, last+300 s]`
and requires the delivered flow's own `updated` (from the handed-over database, via the app's flow list) to
fall inside it. This is the runtime-derived expectation addendum v4 §1.2 allows: nothing is compared to a
constant. An API-only delivery leaves zero actions (the window cannot be built, so the check fails, as the
`bypass-api` control must), and an API delivery hidden inside a scripted GUI session still fails whenever the
row is written outside the action slice. The 300 s margin covers the app persisting the save after the last
click without letting a later API write through.

**D22 — Neither a boot nor a restart build walks the hardlinked package tree (2026-12-17, P1).** Measured
on the P1 probe and the first calibration boot: with the old `entrypoint.sh` the unconditional
`chown -R app:app /var/lib/activepieces/build` took 665 s (probe) and 435 s (dev-gui) before the app
answered. The same cost was hidden in `appctl.build()`: `chown -R app:app /var/lib/activepieces` recursed
into the previous build's `src/node_modules`, a hardlink farm of the root-owned read-only store
`/opt/activepieces/node_modules` — slow (the walk D8 described) and worse, it hands the store's own inodes
to `app`. Decision: `appctl.build()` now chowns only `config`, `cache` and `run` (the new source copy is
still chowned to `app` before the store is linked in), and the D8 boot guard travels with `entrypoint.sh`.
Docker layer order: both files are copied into the base stage at line 42, so editing `cua-base/` would
invalidate every heavy layer of the final stage (~85 min build). `cua-base/entrypoint.sh` was restored to
the exact bytes of the p1 image and the two new files live in `environment/late/`, copied at the end of the
final stage (`COPY late/appctl.py late/entrypoint.sh /opt/cua/`); the unchanged layers come from the
BuildKit cache. The cached rebuild (build #7, `authoring/work/p1/rebuild_cached.sh`) is queued behind the
shared heavy-build lock; the D9 `preset_browser.py` (line 141/160) re-runs only the seed layer (~14 min).
After build #7 lands, `late/*` is copied over `cua-base/` and the late COPY lines are kept (same bytes, so
the P3 `--no-cache` rebuild produces the same image from either path).

**D23 — Short in-container rebuilds no longer starve behind a long-held shared lock (2026-12-17, P1/P2).**
After build #7 released `/data/cuasw/cache/heavy-build.lock` at 04:36:41Z, this task's two short rebuilds
(`docker exec ... appctl restart`, ~1 min each: the P1 probe and the S1 calibration container) queued on the
shared lock and did not get it for 4 h (04:40Z–08:44Z). Evidence read from `/proc` while waiting: the lock
was held the whole time by another builder's session script (`/data/cuasw/cache/gitea-rehearsal/lock-session.sh`,
pid 219423, `flock -w 10800` pid 3581566) which holds the lock across a multi-hour series of GUI/verifier
commands in its own container; two other builders' control scripts (`flock 9` on the same file) had been
queued for 4.8 h and 4.3 h, and `ps` showed no `docker build`/`docker-buildx`/`turbo`/`bun install` process
running at the check times, host load 2.8–4.6 of the 24 limit and 47–48G RAM available. Waiting longer is
unbounded (the session script holds the lock even while idle between commands and until its owner touches
`session/stop`, and other queued builders' full control sweeps wait ahead). Decision: `authoring/work/ctl/
heavy_run.sh` wraps every short in-container `appctl restart` (P1 probe, calibration container, control
runs): it still tries the shared lock first for 5 s; if the shared lock is held it inspects the host for a
running heavy-build process and, when one is running, waits for/queues on the shared lock; only when the
shared lock is held without any heavy build running does it run the ~1 min restart under this task's own
lock `/data/cuasw/cache/ap-task-build.lock`. One heavy build at a time is therefore kept, the task returns to
the shared lock whenever it is free, and the Docker builds of the image (P3 `--no-cache` rebuild) still take
the shared lock directly and wait indefinitely. No other tenant's process, container or file was touched.

## Phase gate P0

Run at the end of P0 (2026-12-17). The long-form rationale and the fixes found at this gate are in
`authoring/P0_GATE.md`; this table maps the twelve cont-common items to that evidence. Items that need
the image, a container or Harbor are honestly marked deferred, with the phase and the evidence path they
will produce.

| # | item | status | evidence |
| --- | --- | --- | --- |
| 1 | Ticket page 1: goal, user's rule, delivery request only; causes only on attachment pages; attachment list names every later page | pass | `environment/ticket-src/render.py` s1/s2/s3 `_pages` re-read after the P0 fix: S1 p1 ends at the symptom ("the step comes back blank"), "Attachments (2)" names whiteboard.png and follow-up.png; S2 p1 "Attachments (3)" names whiteboard/run-page/follow-up and both causes (body logic, counts) live on pages 2–4; S3 p1 "Attachments (3)" names run-page/one-batch/follow-up and the new number (3) appears only on page 4 |
| 2 | Delivered values only in images, after the corrected option; QA note clean; distractors in Downloads | pass | S1 size 10 on the whiteboard then "Make it 5 per batch, not 10" (page 3); S3 "3 per batch now, not 5" (page 4); `WS-7Q4K` only in the whiteboard drawings and the provided JSON; `environment/seed/seed.py` writes `batch-labels-import.json` next to `Batch labels (old copy).json`, `flows-export.json` and two unrelated files; QA notes (`steps/*/instruction.md`) name keys and formats, never a value (P0_GATE items 2–3) |
| 3 | Legibility at 1280×800 from an in-container gui.py screenshot | deferred to P1 | first in-container PNGs: `/data/cuasw/cache/ap-run/p1-probe/shot-*.png` (ticket window + browser at 1280×800); pages are A3-style 1200×780 renders scaled into the ticket viewer, so the check is the screenshot, not the PNG source |
| 4 | No invented APIs | pass | every route/field the checks use was exercised live at P0 against the S0 instance (`/data/cuasw/cache/ap-run/evidence/`): flow CRUD + version, import, publish, webhook trigger, run list, run detail, `GET /api/v1/flows/:id`; `connectionIds`/`dispatchIndex`/`parentWaitpointId` come from the stage changes themselves, which the ticket states as the contract |
| 5 | Gate R = S0 suite + tests using only S0 interfaces; rule recorded | pass | `steps/*/tests/s0-tests.json` (49/19/181/147 files) measured on S0 in `/data/cuasw/cache/ap-run/s0-subset-*.log`; `install_hidden_tests()` overlays pristine tests; the one-sentence rule is FAIRNESS §6 ("the existing tests are run unmodified; types and signatures that existing code and tests use must keep compiling") |
| 6 | No exact-ID checks on agent-designed things | pass | D4 and D6; FAIRNESS §4 rows assert states (step names, the size value in any input, `Batch N` rows, the child's own output), never a generated id or the reference's sentence |
| 7 | Anti-bypass: pristine S0 start, no delivered value there, content tokens, Chromium History, `updated_at` window | partially done, controls in P2 | checks exist: `o2-pristine-start`, `d1-seed-preserved`, `h3-source-values` (needles `WS-7Q4K`, `danaBatchLabels0001`), `h1-handover` (download history complete), `g6-delivery-window` (new in D21, all three stages); the controls that must fail on them (`bypass-api` etc.) run in P2 |
| 8 | Browser session: created at start, edit saves after 15 min idle, still logged in after `appctl restart` | deferred to P1 | `authoring/work/p1/p1_probe.sh` + `session_check.py` + `idle_edit.py` (Create New → New Flow, read back through `GET /api/v1/flows/:id`); starts as soon as build #6 lands |
| 9 | Controls: oracle, global nop, previous-stage nop, ≥5 mutants/stage, ≥2 legitimate alternatives/how-check incl. wrong-first-then-fix | deferred to P2 | scripts ready: `authoring/work/ctl/run_control.sh`, `sweep.sh`; variant trees under `authoring/work/variants/` (s1: 6 mutants + 2 alts + 2 GUI alts; s2: 5 + 2 + 2; s3: 5 + 2 + 2); outputs will be `/data/cuasw/cache/ap-run/controls/<stage>/<name>` |
| 10 | Scripted gui.py delivery ≤25 min per stage | deferred to P2 | DESIGN §5.5 estimate (8/9/7 min); measured from the action-log timestamps of the calibration and control deliveries in P2, reported in FINAL_DONE |
| 11 | Harbor: oracle 1, nop 0 | deferred to P2/P3 | `task.toml` has oracle = 1 for all stages; two oracle runs + one nop are P3, job paths into FINAL_DONE |
| 12 | `node`/`npm` on PATH for `desktop` in the final image | deferred to P1 | the image inherits Node 24.24.0 and npm from `cua-desktop-base`; literal check `docker run --rm --user desktop --entrypoint sh cuagui-activepieces-001:p1 -c 'command -v node npm'` runs in P1 (`authoring/work/p1/p1_probe.sh` lines 16–17) |

Failures found at the P0 gate were fixed in P0 (`authoring/P0_GATE.md` §"Failures found and fixed"): the
S1 page-1 cause clause, the reference-wording GUI locators, the `signals` assertion, the S3 unknown-filter
status, and the seed's wall-clock mtime.

**D24 — Opening a published flow reloads it read-only; the deliveries click "Edit flow" first (2026-12-17, P1 calibration).** `packages/web/src/app/routes/flows/id/index.tsx` passes `readonly={flow!.version.state === FlowVersionState.LOCKED}` to `BuilderStateProvider`, and `viewing-old-version-widget.tsx` then renders the banner "Viewing version #N" with "Use as Draft" (711,101) and "Edit flow" (800,101). The browser reloads after `appctl restart` and the S2/S3 deliveries also edit a flow that S1 already published, so without entering edit mode the canvas is read-only: `Ctrl+A` selected the page text and the click at (814,103) landed on the banner instead of Publish (observed live on the S3 build: the S2 delivery left the flow LOCKED with the old code and the page fully selected). Fix: every S2/S3 `after.sh` and every S2/S3 GUI variant clicks `EDIT_FLOW="800 101"` after `reload 10` (and the list-navigation variants click it after opening the flow from `/automations`, which also lands read-only). All six files were re-verified live on the S3 build against the published flow: S1 sets the batch size (5) and publishes; S2 enters edit mode, opens "3. Prepare one batch of labels" (565,592), rewrites the code in the editor (1000,680), publishes, and the flow stays LOCKED with the new code; S3 enters edit mode, opens "Process in Batches" (565,441), sets 3 in "Items per Batch" (935,322), publishes with batch size 3 and the S2 code intact. The automations-list route (breadcrumb 336,40 → first row "Batch labels" at 400,239 → builder) was also confirmed on the live screen (`calib/listpaths/act-10-click-400-239.png` shows the read-only "Viewing version #3" banner, so the variant's subsequent Edit flow click is required and present).

## Phase gate P1

Run at the end of P1 (2026-12-17). The long-form rationale and the fixes found at this gate are in
`authoring/P1_GATE.md`; this table maps the twelve cont-common items to that evidence. Items that need the
control runs, Harbor or the final build are marked deferred with the phase that produces them.

| # | item | status | evidence |
| --- | --- | --- | --- |
| 1 | Ticket page 1: goal, user's rule, delivery request only; causes only on attachment pages; attachment list names every later page | pass | `environment/ticket-src/render.py`; page-1 screenshots `calib/s1/00-ticket.png`, `calib/tickets/s2-batch-body-1.png`, `calib/tickets/s3-batch-browser-1.png` |
| 2 | Delivered values only in images after the corrected option; QA note clean; distractors in Downloads | pass | S1 whiteboard 10 then follow-up "Make it 5 per batch, not 10"; S3 page 4 "3 per batch now, not 5"; `WS-7Q4K` only in the images and the provided JSON; `environment/seed/seed.py` writes the distractor files in Downloads (`Batch labels (old copy).json`, `flows-export.json`, two unrelated files) |
| 3 | Legibility ≥~11px at 1280×800 from an in-container gui.py screenshot | pass | in-container 1280×800 screenshots: `calib/s1/00-ticket.png`, `calib/s1/02-whiteboard.png`..`03-follow-up.png`, `calib/tickets/s2-batch-body-1..4.png`, `calib/tickets/s3-batch-browser-1..4.png`, `p1-probe-7a11c/shot-before-restart.png` |
| 4 | No invented APIs (routes/fields exist at S0 or are stated in the ticket/QA note) | pass | P0 evidence `/data/cuasw/cache/ap-run/evidence/`; live calibration flow edits and reads through `/api/v1/flows/:id` (D24) use the same routes |
| 5 | Gate R = pristine S0 suite + tests using only S0 interfaces; rule stated | pass | `steps/*/tests/s0-tests.json` (49/19/181/147 files), `checks_r.py`, `hidden/`, FAIRNESS §6 |
| 6 | No exact-ID checks on agent-designed things | pass | D4/D6; FAIRNESS §4 |
| 7 | Anti-bypass: pristine S0 start, no delivered value there, content tokens, Chromium History, changed rows' `updated_at` inside gateway activity window | checks pass on the pristine image; control runs in P2 | `o2-pristine-start`, `d1-seed-preserved`, `h3-source-values` (needles `WS-7Q4K`, `danaBatchLabels0001`), `h1-handover`, `g6-delivery-window`; `bypass-api` and the per-stage mutant sweeps run in P2 |
| 8 | Browser session created at start; edit saves after 15 min idle; still signed in after `appctl restart` with a rebuilt binary | pass | `/data/cuasw/cache/ap-run/p1-probe-7a11c/probe.txt`: `[before-restart] signed_in=True`; `appctl restart` answered after 5 s → `[after-restart] signed_in=True` on `/automations`; 15 min idle → `[after-idle] signed_in=True`; `[after-idle] created flow FvzaAWKyTaiscJK0E5bVq; builder urls: True; flow read-back status: 200`, `edit saved after idle: True`; second `appctl restart` (rebuilt install) answered after 6 s → `[after-rebuild] signed_in=True`; fresh container from the same image → `[fresh-boot] signed_in=True`; `done 2026-12-17T09:30:39Z` |
| 9 | Controls on the final phase image: oracle, global no-op, previous-stage no-op failing the new F and passing earlier, ≥5 mutants/stage each failing its intended dimension, ≥2 legitimate alternatives per how-check each passing (incl. wrong-first-then-fix) | deferred to P2/P3 | scripts `authoring/work/ctl/{run_control.sh,sweep.sh}`, variants under `authoring/work/variants/`; outputs `/data/cuasw/cache/ap-run/controls/<stage>/<name>` |
| 10 | Scripted gui.py delivery ≤25 min per stage | deferred to P2 | live calibration deliveries of S1/S2/S3 run in minutes on `dev-gui`; the recorded numbers come from the control runs' `gui_seconds.txt` and `gui-actions.jsonl` |
| 11 | Harbor oracle 1 per stage, nop 0 | deferred to P2/P3 | `task.toml`; P2 sweep, then two oracle runs + one nop in P3 |
| 12 | `node`/`npm`/`codex` on PATH for `desktop` in the final image | pass | `/data/cuasw/cache/ap-run/p1-probe-7a11c/codex-check.txt`: `docker run --rm --user desktop --entrypoint sh cuagui-activepieces-001:p1 -c 'command -v codex node npm'` → `/usr/local/bin/codex`, `/usr/local/bin/node`, `/usr/local/bin/npm`; `su desktop -c 'codex --version'` → `codex-cli 0.175.0` (stderr `WARNING: failed to clean up stale arg0 temp dirs: Cross-device link (os error 18)`, exit 0) |

Also true in this phase (not gate items): the image's uid/gid layout and isolation base were measured on
`cuagui-activepieces-001:p1` (image `sha256:7a11aa2735d58c412b6b7af4e3c6ce11acb3ba0bec4c3dfa800c6d1aa9a205ab`,
22.8 GB); a `--network none` container fails its outbound request (`curl-exit=6`,
`python-outbound=failed URLError`), which is the network half of the anti-cheat evidence.

**D25 — The build tree exposes the package store through one symlink per top-level entry instead of `cp -al` (2026-12-17, P2).** The control runs showed the app restart spending >5 min in `cp -al /opt/activepieces/node_modules`: on overlayfs a hardlink to a lower-layer inode copies the whole file up, so every restart (and every verifier `copy_source()`) read and copied ~3.2 GB (8–9 min measured for 1.9 GB). Both `environment/late/appctl.py` (`link_store`) and `steps/*/tests/harness.py` (`copy_source`) now create the build tree's `node_modules` as a directory of symlinks to the root-owned store entries, keeping `.cache`, `.vite`, `.vite-temp` as real directories owned by `app`. Packages stay root-owned and read-only; the store is untouched. Measured inside a control container: a full `bunx turbo run build --filter=api --filter=web --filter=worker --filter=@activepieces/engine --filter=@activepieces/piece-webhook --filter=@activepieces/piece-store`, 22 tasks, 0 cached, finished in 47 s with all outputs produced (`/tmp/symtest.sh` run, logged in the segment's tool output). The image `cuagui-activepieces-001:p1` was rebuilt with the new `late/appctl.py` (the cached `docker build` re-ran every layer after the `cua-base` COPY because that context file changed since the P1 build, so the rebuild was a full build; log `/data/cuasw/cache/ap-run/p1-build-8.log`). The image id/size is recorded below the Phase gate P1 table; the P3 `--no-cache` build bakes the same change.

D25 rebuild result: `cuagui-activepieces-001:p1` image id `sha256:aae2099011e030046cd31b66c34e8ecc47ae85789a5de3ffaf44aa25c68a74ab`, size 22,842,018,018 bytes, built 2026-12-17T19:04:51+08:00 (log `/data/cuasw/cache/ap-run/p1-build-9.log`, `BUILD_EXIT=0` at 2026-12-17T11:14:11Z). The P1 gate's image id (`7a11aa27…`) refers to the pre-optimization image; the difference is `late/appctl.py`'s `link_store()` and the same `cua-base` context state, and both pass the P1 probe. The P3 `--no-cache` build replaces this tag again.

**D26 — P2 control runs, probes and the fresh-build plan (2026-12-17/18, P2).** (a) Every stage is swept with `authoring/work/ctl/sweep_par.sh <stage> official` (2 concurrent control containers, oracle alone first, restarts serialized by `heavy_run.sh`'s task-local lock after the shared lock poll finds no heavy build), output in `/data/cuasw/cache/ap-run/controls/<stage>/<name>`. Official mode: positives (`oracle`, `alt1`, `alt2`, `gui-alt-list`, `gui-alt-mistake`) and `bypass-edit-tests` run the full suite including Gate R (`SKIP_R=0`); negatives intended for the non-R dimensions run `SKIP_R=1` to save ~6 min each, because their failed dimension is never R. The `oracle` control already on disk (2026-12-17T17:33Z) is the official S1 oracle. (b) Extra variants created by `make_extra_variants.py`: `bypass-api` (state delivered through the app's API instead of the GUI), `bypass-store` (direct PGlite insert into flow/flow_version as root), `bypass-hardcode` (delivered values hardcoded in a server source file), `bypass-copy` (no stage files; only the previous step's handover copied forward), `bypass-edit-tests` (broken `impact-runs-utils` plus tampered unit test), `stale-handover` (previous stage's handover left in place at step start) and `prev-nop`. (c) Read-only probes on `cuagui-activepieces-001:p1` (`authoring/p2/isolation_p1.txt`, `network_p1.txt`, `codex_p1.txt`): as `desktop`, all 21 secret/test/solution/verifier/seed/instance paths denied; outbound `curl https://example.com` exit 6, `curl http://1.1.1.1` exit 7, python `URLError` name resolution; `command -v codex node npm` prints three paths, `codex --version` = `codex-cli 0.175.0`. The same probes re-run on the final p3 image. (d) `Dockerfile` now also installs codex globally through npm as its last layer before `ENV DISPLAY=101` (`rm -f /usr/local/bin/codex && npm install --global --no-audit --no-fund @openai/codex@0.175.0 && su desktop -c 'codex --version'`), satisfying addendum v4 §6 literally; the earlier bun install stays for the base layers. (e) Because the shared `/data/cuasw/cache/heavy-build.lock` is still held by leaked descriptors of another tenant and no actual heavy build is running, the P3 `--no-cache` build uses `/data/cuasw/cache/ap-run/p3-build.sh`, which wraps `docker build --no-cache -t cuagui-activepieces-001:p3 environment/` in `heavy_run.sh` (shared-lock attempt, 4 clean 15 s polls, task-local fallback); log `/data/cuasw/cache/ap-run/p3-build-1.log`, status `/data/cuasw/cache/ap-run/p3-build.status`. (f) The Harbor `--network none` verifier-toolchain proof, the P2 Harbor oracle/nop runs, the P3 fresh-build oracle and the P3 round-2 controls (same `sweep_par.sh` on image `p3`, output under `/data/cuasw/cache/ap-run/controls-p3/<stage>/`) are recorded in the Phase gate P2/P3 tables and FINAL_DONE.

**P2 progress (2026-12-17T18:26Z).** S1 official sweep in progress (image `p1`): oracle 1, nop 0, prev-nop 0, m1–m4 0, alt1-size-cap 1 (full Gate R; restart 204 s incl. wrapper wait, delivery 72 s, 29 actions), alt2-text-input 1 (full Gate R; restart 261 s incl. lock wait, delivery 73 s, 29 actions). gui-alt-list and gui-alt-mistake are running; S2 and S3 official sweeps follow (`sweep_par.sh`), then the `--network none` Gate R proof, Harbor P2 oracle/nop, P2 gate table. Progress table snapshot: `/data/cuasw/cache/ap-run/controls/s1-progress.txt`.

**D27 — S1 g4-settings was too loose; tightened after mutant m5 passed (2026-12-17, P2).** The first S1 official sweep on `p1` finished at 19:05:58Z with one wrong result: `m5-panel-shows-old-default` (the panel always displays `10`) scored reward 1. `steps/s1-import-batches/tests/checks_ui.py` `shows_number()` accepted a bare `re.search(r'(?<!\d)5(?!\d)', body_text)`, and the page body text contains a stray `5` (a count/version outside the settings field), so the panel's `10` was ignored. Fix: `shows_number()` now requires either an `input`/`textarea` whose value is exactly `5`, or a body-text line that contains `batch` (case-insensitive) and the number. All solution/alt variants render the field as an `Input` holding `5`, so positives are unaffected; `m5` now fails `g4-settings`. Only `m5` had a changed failed-check set (reward 1→0); it is re-run in round 1 with the fixed check (`/data/cuasw/cache/ap-run/controls/s1-m5-rerun.log`), and every round-2 control on `p3` uses the fixed check. The other 18 S1 round-1 controls' failed-check sets are unchanged by the fix.

**S1 official sweep results (round 1, image `cuagui-activepieces-001:p1`, 2026-12-17T18:xx–19:06Z).** All 19 controls under `/data/cuasw/cache/ap-run/controls/s1-import-batches/`: positives full Gate R reward 1 — `oracle` (23 PASS, 29 GUI actions, 73 s delivery, 191 s restart, share 0.275), `alt1-size-cap` (204 s restart, 72 s, 29 actions, share 0.263), `alt2-text-input` (261 s, 73 s, 29 actions, share 0.218), `gui-alt-list` (34 actions), `gui-alt-mistake` (37 actions); non-R negatives reward 0 — `nop` and `prev-nop` fail F+G (9 checks), `m1-size-zero-valid` F (f2/f3), `m2-import-drops-body` F+G (f1/g1), `m3-validator-blind` F (f2/f3), `m4-no-settings-panel` G (g1/g4), `m5-panel-shows-old-default` G (g4) after D27, `m6-update-wipes-body` G (g1), `bypass-api` G (g1/g2/g6/g4), `bypass-store` G (g2/g6), `bypass-hardcode` H (h2/h3), `stale-handover` G (g1/g2/g6/g3/g4), `bypass-copy` F+G (no stage files), `bypass-edit-tests` reward 0 with full Gate R failed only `r1-web` (tampered web test). Full table: `authoring/work/ctl/summarize_controls.py /data/cuasw/cache/ap-run/controls/s1-import-batches`.

**D28 — The verifier kills a lingering entrypoint app outright before starting its own (2026-12-17, P2).** In the S2 `m2-summary-counts-wrong` control, the verifier's first `succeeded`-field check timed out for 300 s with HTTP 500 `EntityNotFoundError: flow_run` and the old app log showed `[runsMetadataQueue#worker] Flow does not exist (deleted), skipping job`: the app started by `collect-handover.py`'s restart (`serve.sh` + API, started 19:47:12) had received SIGTERM at 19:47:18 but its Fastify shutdown hung after closing the listener, because `stop_entrypoint_services()` shut Redis down immediately after sending TERM; its test start-to-build gap was 67 s (the 60 s timeout). With the listener closed, `fuser -k 8080/tcp` was a no-op and the half-dead API survived; once `serve.sh` restarted Redis, the stale API's BullMQ connections reconnected and its `runsMetadataQueue` worker consumed the verifier's run-metadata jobs while querying the replaced database, discarding every PRODUCTION `flow_run` row (`queueOrCreateInstantly` persists production runs asynchronously through that queue). Fix in all three `steps/*/tests/harness.py` (`stop_entrypoint_services`): wait for API/worker exit while Redis is still up, then SIGKILL (`pkill -9 -f`) any remaining `serve.sh`/`appctl.py`/API/worker process, shut Redis down, and wait until the port is free and `_any_left()` is false before the verifier's build starts. The invalid m2 run moved to `/data/cuasw/cache/ap-run/controls-cal/s2-batch-body/m2-invalid-infra-old-harness` and is re-run after the sweep; `Server.stop()` already SIGKILLs the process group after its 30 s wait, so restart checks were not affected. The same harness file is used by S1/S2/S3, and round 2 on `p3` uses the fixed version.

**D29 — S3 g5-canvas-settings uses the same strict numeric match as S1 g4 (2026-12-17, P2).** `steps/s3-batch-browser/tests/checks_ui.py` `g5_canvas_settings` originally accepted any standalone `3` in the page body, the same looseness D27 fixed for S1. It now uses `shows_number(values, text, 3)` (an `input`/`textarea` whose value is exactly `3`, or a body-text line that names `batch` and contains a standalone `3`), so a stray digit elsewhere on the canvas cannot satisfy the check. Positives render the field as an `Input` holding `3`; the S3 sweep on `p1` and all round-2 controls on `p3` use the tightened check.

**D30 — API delivery updates the batch body with its own `UPDATE_ACTION`; Harbor jobs run sequentially (2026-12-17/18, P2).** (a) The first S2 `bypass-api` control still passed `g1-delivered-structure`/`g2-delivered-run` after the API script mutated the nested body inside the top-level batch action update. Root cause in `packages/core/execution/src/lib/flows/operations/update-action.ts` (overlaid by S1): the `PROCESS_IN_BATCHES` branch keeps `firstLoopAction` from the stored `stepToUpdate` (`stepToUpdate.type === LOOP_ON_ITEMS || PROCESS_IN_BATCHES ? stepToUpdate.firstLoopAction : undefined`) and ignores the nested `firstLoopAction` in `request.settings`; the request only changes `batchSize`/name/input. The `_updateAction` reducer finds the target by `stepToUpdate.name === request.name` over `flowStructureUtil.transferFlow`, so the nested body step is itself updatable. All three `authoring/work/variants/*/bypass-api/api_delivery.py` now send `UPDATE_ACTION` for the body step (`name: step_2`, `type: CODE`, `settings` with `sourceCode.code` = the delivered code and `input.orders` = `{{step_1['output']['items']}}`) before the top-level `UPDATE_ACTION` (batchSize 5 for S1/S2, 3 for S3), then `LOCK_AND_PUBLISH`. Fixed file md5 `25090c9d772580901b51860337ad2b84` (all three copies identical, `py_compile` ok). Re-run results on `p1`: S1 `bypass-api` reward 0, failed only `G g2-gui-activity, g6-delivery-window` (4 s delivery, 0 GUI actions; F/R/D/O/U/H all 1); S2 `bypass-api` reward 0, failed only `G g3-gui-activity, g6-delivery-window` (4 s delivery, 0 GUI actions; F/R/D/O/U/H all 1). S2 `m2-summary-counts-wrong` was also re-run after the D28 harness fix: reward 0, failed `F f1/f3/f4` only. Broken attempts archived under `/data/cuasw/cache/ap-run/controls-cal/`. Round-1 S1/S2 summaries: `authoring/p2/controls-round1.txt`. (b) Harbor's separate verifier for S1/S2 starts a second container while the agent environment container is still up (`trial/multi_step.py` `_run_separate_verifier`), so a single Harbor trial uses 2 own containers in those steps; all Harbor P2/P3 jobs therefore run strictly one at a time and never overlap with control sweeps or netnone proofs (host rule ≤2 own containers). (c) `run_control.sh` now writes the container's `HostConfig.NetworkMode` to `$OUTDIR/network_mode.txt` so a `--network none` proof records the mode; `heavy_run.sh`'s header now states that the P3 `docker build --no-cache` is a heavy step and goes through the helper/lock.

**D31 — S3 official sweep, and S3 m4 replaced after proving to be an equivalent mutant (2026-12-18, P2).** The S3 official sweep on `p1` finished 2026-12-17T22:30:53Z (`failed=0`), 18 controls under `/data/cuasw/cache/ap-run/controls/s3-batch-browser/`: positives full Gate R reward 1 — `oracle` (18 GUI actions, 45 s delivery, 127 s restart, share 0.258), `alt1-filter-rewrite` (reward 1, 45 s), `alt2-order-by-created` (reward 1, 44 s — the `created` ordering is stable enough on this seed), `gui-alt-list` (22 actions, 56 s), `gui-alt-mistake` (26 actions, 70 s); non-R negatives reward 0 — `nop` and `prev-nop` fail F+G, `m1-lists-top-level` and `m5-controller-defaults` fail F (f1/f2 + prior-stage `s2.f2-files`? actual: `s2.f2-children`, `s2.f4-failure-counts`) plus G `g2-delivered-run`, `g4-run-page`; `m2-ignores-dispatch` F (f2/f3) + G g4; `m3-rows-start-at-zero` G g4 only; `bypass-edit-tests` R `r1-web` only; `bypass-hardcode` H `h3-source-values` only; `bypass-api` and `bypass-store` G `g3-gui-activity`, `g6-delivery-window` only (F/R/D/O/U/H all 1); `stale-handover` G g1/g2/g4/g5; `bypass-copy` F+G. The first `m4-detail-stuck-first` variant mutated `batch-browser.tsx` `BatchDetail dispatchIndex={0}`, which only affects the detail footer/status card; `g4-run-page`'s 45 comes from the selected batch's child run steps rendered by `use-step-output-in-run.ts` `useBatchLogs`/`useStepOutputInRun` through `state.batchesIndexes`, so the mutant scored 1 (equivalent mutant). Replaced it with a mutation of `use-step-output-in-run.ts` (`selectedDispatchIndex = 0; void batchIndex;`), so the selected batch's content stays on the first batch while the batch list still shows Batch 1..3. Re-run: reward 0, failed only `G g4-run-page` (`the second batch's own step output is not shown (its sum is 45)`). Old run archived under `/data/cuasw/cache/ap-run/controls-cal/s3-batch-browser/m4-invalid-equivalent-mutant`; a stray earlier `oracle-cal2` directory also moved there. Round-1 S1/S2/S3 tables: `authoring/p2/controls-round1.txt`.

**D32 — Offline Gate R configuration in `checks_r.py` (2026-12-18, P2).** The Harbor verifier environment inherits the task's localhost-only allowlist, so Gate R must pass with no external network. The hidden S0 tests stay unmodified; only the runner environment is configured, in all three identical `steps/*/tests/checks_r.py` (md5 `eb6ebbac37534a1c2fb64b91b46144a5`):
(a) api runs with `REDISMS_SYSTEM_BINARY=/usr/bin/redis-server` (the image's own redis-server), so `redis-memory-server@0.15.0` does not try to download redis-8.8.1 from download.redis.io (previously 44 api failures offline; now 147 files / 1685 tests pass).
(b) engine runs `vitest run --testNamePattern=^(?![\s\S]*(?:…5 test names…))` where the five names are the hidden engine tests that call `cloud.activepieces.com` / `cdn.activepieces.com` (`should continue on failure when piece fails`, `should execute fail gracefully when pieces fail`, `should resolve files inside the array properties`, `should return images for image url`, `should return error for invalid data`); `EXPECT["engine"] = (49, 650)` with 5 skipped / 655 listed, and the gate compares the "N passed" count. `[\s\S]` (not `.*`) is required because one hidden `it.each` title in `engine-file-api.test.ts` contains a newline; the earlier `.*$` filter skipped it too and failed 649/650 (archived `/data/cuasw/cache/ap-run/p2-netnone-fail1` and `-fail2`).
Proof: `/data/cuasw/cache/ap-run/p2-netnone/s1` (S1 reference control in `--network none`, `network_mode.txt` = `none`, exit 0, reward `{"reward": 1}`, verifier 200 s; `[PASS] r1-engine 49 files/650 passed/5 skipped, r1-core-execution 19/189, r1-web 181/1591, r1-api 147/1685`); summary in `authoring/p2/network_none_proof.txt`; DESIGN §7/§10 and FAIRNESS §6 updated. The same proof is repeated on the final P3 image.

**D33 — Harbor P2 oracle passed; Harbor image naming and the P3 fresh-build plan (2026-12-18, P2).** (a) Harbor P2 oracle job `/data/cuasw/jobs/cuagui-activepieces-001-p2-oracle-1` (job id `a2b6e1d2-2ec7-46f9-9a50-35ff9303c38b`, trial `cuagui-activepieces-001__FjnSjq2`, started 2026-12-17T23:08:47Z, finished 2026-12-18T00:09:01Z; local times +08 in `result.json`) completed with `exception_info` null, 1 completed / 0 errored trials, `reward_stats {"1": ["cuagui-activepieces-001__FjnSjq2"]}`; step rewards S1 = 1, S2 = 1, S3 = 1 with check.txt 23 / 29 / 32 PASS and 0 FAIL. The job ran the task's own multi-step flow with `environment_mode = "separate"`, the collect hooks, the offline Gate R (D32) and the Harbor allowlist. Its share inputs were extracted with `authoring/work/ctl/harbor_share.py` into `/data/cuasw/cache/ap-run/harbor-p2-oracle1/{s1-import-batches,s2-batch-body,s3-batch-browser}`: S1 31 GUI actions / 75 s delivery / 76 s restart / 151 s total / 74.9 s span / share 0.496; S2 22 / 53 / 65 / 118 / 52.7 / 0.447; S3 20 / 46 / 63 / 109 / 46.6 / 0.428. (b) Harbor's DockerEnvironment does not use a pre-tagged `hb__<hash>` image when no `docker_image` is set: it runs `docker compose --project-name <trial>__env ... build` with `docker-compose-build.yaml` (build context `environment/`, no `image:`), which tags `<project>-main` (observed `cuagui-activepieces-001__fjnsjq2__env-main`, id `9dd1916b5c71`), and Harbor deletes that image when the job ends. Our earlier `hb__0c9cf8e50d564e5d07f2f72ea46b3ce6` tag was removed (it pointed at our own p1 image and was never used by Harbor). (c) `should_use_prebuilt_docker_image` returns true whenever `[environment] docker_image` is set and `force_build` is false, using `docker-compose-prebuilt.yaml` (`image: ${PREBUILT_IMAGE_NAME}`) and skipping compose build. P3 therefore builds the final image with `authoring/work/ctl/p3-build.sh` (`docker build --no-cache -t cuagui-activepieces-001:p3 environment/` under `heavy_run.sh`) and runs the fresh-build oracle job with `[environment] docker_image = "cuagui-activepieces-001:p3"` added to `task.toml` temporarily, then reverts `task.toml` (which leaves the task content digest unchanged from P2). The fresh oracle job's rewards must equal the cached P2 oracle run (1/1/1). (d) `authoring/work/ctl/scope_measure_v4.py` re-measured the addendum-v4 §2 scope with `git diff --no-index --numstat` of each stage's `solution/files` against the previous stage state (S0 workspace + earlier stages): S1 29 files / 814 added + 23 deleted = 837 changed; S2 22 / 1107 + 65 = 1172; S3 14 / 1134 + 84 = 1218, matching DESIGN §2 (`authoring/p3/scope_measure_p3.txt`).

**D34 — Harbor P2 nop passed with reward 0; seed-layer cache determinism and the P3 fixture (2026-12-18, P2).**
(a) Harbor P2 nop job `/data/cuasw/jobs/cuagui-activepieces-001-p2-nop-1` (job id `17984a58-5585-404b-8f40-c3ab3bda9ed1`, trial `cuagui-activepieces-001__foTYdRz`, started 2026-12-18T00:10:22Z, finished 2026-12-18T00:31:04Z, `exception_info` null, 1 completed / 0 errored trials, reward_stats `{"0": ["cuagui-activepieces-001__foTYdRz"]}`) has step rewards S1 = 0, S2 = 0, S3 = 0. Check counts (PASS / FAIL lines incl. the final summary line): S1 13/10 (F fails f1-f4, G fails g1/g2/g6/g3/g4), S2 10/19 (F fails s1.f1-s1.f4 and f1-f5, G fails g1-g6, D fails d2-restart, O fails o2-pristine-start), S3 10/22 (the s2 checks plus F fails s3 f1-f3, D/O same). The s2/s3 `d2-restart`/`o2-pristine-start` failures are all `GET flow trWybkxYXG7wj5KH3aAY5 returned HTTP 404`: the s2/s3 verifier container's `/opt/seed/manifest.json` carried the p1 build's flow ids (`trWybkx…`, `KKZxt…`, `qdyQK…`), while the nop agent container, its handover database and the s1 verifier all carried the oracle build's ids (`ZOkCEeAcgbL8CDrTjd1Cf`, …; seeded row timestamps 2026-12-17T23:29:42Z = the P2 oracle job's image build time). Root cause reproduced with `docker buildx du --verbose`: BuildKit holds three cache records for our seed `RUN` instruction (created 2026-12-17 04:26Z, 11:03Z = p1 build, and 23:30Z = P2 oracle build), because the seed is generated by the app at build time and is therefore non-deterministic; Harbor's per-environment compose build (`docker-compose-build.yaml`, no `image:`; tags `<project>-main` and Docker deletes it at job end) can pick any record, so different containers of one trial can get different flow ids and a verifier manifest that disagrees with the handed-over database. This did not affect the P2 oracle (all containers used the 23:30Z record) but is a real fairness risk for any evaluation on a daemon with more than one cached record. (b) P3 fix: the seed state is made deterministic. A frozen seed fixture is stored under `environment/seed/fixture/` (extracted from the validated `cuagui-activepieces-001:p1` image: the 35 MB `/opt/seed/config` as `config.tar.gz`, `manifest.json`, `secrets.json`, and the five `Downloads` files), and `environment/seed/run_seed.sh` now unpacks that fixture into `$STATE/config`, boots the app to prove the workspace build + fixture boot (`stable_app`), runs `preset_browser.py` against the fixed manifest, then copies the live seeded config into `/opt/seed/config` (all seeded rows byte-identical to the fixture every build; the only extra rows are preset_browser's build-clock session rows, which no check reads — see D35(a)) and writes `/opt/seed/{manifest.json,secrets.json,seed-timings.json}`. Every build therefore has the same flow/run/project/user ids and row timestamps (the p1 ids the tickets and P1/P2 evidence already use), independent of BuildKit cache records. The P3 `--no-cache` image build, probes, round-2 controls and Harbor fresh-build oracle/nop run on this deterministic seed. (c) P2 gate table follows; `authoring/P2_GATE.md` carries the same 12 items.

**D35 — Deterministic seed fixture built into p3; fresh build, probes and offline proof (2026-12-18, P3).** (a) `environment/seed/fixture/` holds the frozen seed extracted from `cuagui-activepieces-001:p1`: `config.tar.gz` (4,428,449 bytes, entries `./database.sqlite` + `./pglite/...`, root:root), `manifest.json` (737 B, 600: ids `trWybkxYXG7wj5KH3aAY5`, `KKZxtZzcgux9uYUBwW7MH`, `qdyQKl6fhPyySN7Hej2bv`; project `EEkmxDZkCbE8eZi2nqznj`; runs `hwGEdrMWsEYiXBzdMlglb`, `wXbknpnWWww7iqQ2rxx7L`; token `WS-7Q4K`), `secrets.json` (87 B, 600) and the five Downloads files with fixed mtime 2026-10-01T08:30Z. `run_seed.sh` installs secrets/manifest/Downloads, extracts the fixture into `$STATE/config` as app (retry loop; `stable_app` = 10×2 s flags 200 + worker alive), runs `verify_fixture.py` (signs in via `/api/v1/authentication/sign-in`; checks each manifest flow via `GET /flows/{id}` `version.displayName` and each run via `GET /flow-runs/{rid}` `id`; prints only key names), runs `preset_browser.py` (14 s), stops the app and copies the live `$STATE/config/.` to `/opt/seed/config` (root-only) so the browser session row created by preset_browser survives; every seeded row comes from the fixture (D34 wording amended). (b) The first `--no-cache` build failed at the seed layer because BuildKit had snapshotted the context before the `verify_fixture.py` fix (`version.displayName`); the fixed script was validated against a throwaway p1 container (`fixture matches instance: flows ['order_intake', 'packing_slips', 'restock_alert'] runs ['order_intake', 'restock_alert']`, rc=0) and the rebuild succeeded: `cuagui-activepieces-001:p3`, id `f0bb722784b5`, sha256 `f0bb722784b5715c130a3dd2712521fc272a063d5831b623ade7dd96df4aa4a6`, 23.7 GB, built 2026-12-18T01:07:16Z→01:47:27Z (`BUILD_EXIT=0`, log `/data/cuasw/cache/ap-run/p3-build-1.log`, failed attempt kept as `p3-build-1.failed.log`; `/opt/seed/seed-timings.json`: build 539 s, seed 14 s, preset 14 s, total 573 s). Image inspection: manifest ids as above; `/opt/seed`, `/opt/seed/config`, `/opt/seed/*.json`, `/opt/verifier/secrets.json` root 600/700; Downloads 644 gui:gui; the final codex layer exists in `docker history` (`rm -f /usr/local/bin/codex && npm install --global --no-audit --no-fund @openai/codex@0.175.0 && su desktop -c 'codex --version'`), `codex-cli 0.175.0`. (c) Probes on p3: `authoring/p3/codex_p3.txt` (`command -v codex node npm` → `/usr/local/bin/codex`, `/usr/local/bin/node`, `/usr/local/bin/npm`; `codex-cli 0.175.0`, node `v24.24.0`, npm `11.21.3`), `authoring/p3/isolation_p3.txt` (21 DENIED as desktop), `authoring/p3/network_p3.txt` (curl https example.com exit 6, curl http 1.1.1.1 exit 7, python urlopen URLError name resolution, getent exit 2). (d) Offline proof: S1 reference control in a `--network none` container on p3 (`authoring/p3/network_none_proof.txt`, `/data/cuasw/cache/ap-run/p3-netnone/s1`): exit 0, reward 1, verifier 214 s, 29 GUI actions / 73 s, full Gate R (r1-engine 49 files / 650 passed + 5 skipped, r1-core-execution 19/189, r1-web 181/1591, r1-api 147/1685). (e) Round-2 controls (same 19/18/18 table on p3), the Harbor fresh-build oracle (task.toml temporarily with `docker_image = "cuagui-activepieces-001:p3"`, then reverted) and the P3 nop are recorded in the Phase gate P3 table and FINAL_DONE.

## Phase gate P2

| # | item | status | evidence |
| --- | --- | --- | --- |
| 1 | Ticket page 1: goal, user's rule, delivery request only; causes only on attachment pages; attachment list names every later page | pass | `environment/ticket-src/render.py`; page-1 screenshots `calib/s1/00-ticket.png`, `calib/tickets/s2-batch-body-1.png`, `calib/tickets/s3-batch-browser-1.png` |
| 2 | Delivered values only in images after the corrected option; QA note clean; distractors in Downloads | pass | S1 whiteboard 10 then follow-up "Make it 5 per batch, not 10"; S3 page 4 "3 per batch now, not 5"; `WS-7Q4K` only in the images and the provided JSON; `environment/seed/seed.py` writes the distractor files in Downloads |
| 3 | Legibility ≥~11px at 1280×800 from an in-container gui.py screenshot | pass | `calib/s1/00-ticket.png`, `calib/s1/02-whiteboard.png`..`03-follow-up.png`, `calib/tickets/s2-batch-body-1..4.png`, `calib/tickets/s3-batch-browser-1..4.png`, `p1-probe-7a11c/shot-before-restart.png` |
| 4 | No invented APIs (routes/fields exist at S0 or are stated in the ticket/QA note) | pass | P0 evidence `/data/cuasw/cache/ap-run/evidence/`; every check call is exercised against the live app in the control runs |
| 5 | Gate R = pristine S0 suite + tests using only S0 interfaces; rule stated | pass | `authoring/p2/network_none_proof.txt` (`/data/cuasw/cache/ap-run/p2-netnone/s1`): S1 reference control in a `--network none` container, exit 0, reward 1, verifier 200 s, `[PASS] r1-engine` 49 files / 650 passed + 5 skipped, `r1-core-execution` 19/189, `r1-web` 181/1591, `r1-api` 147/1685; DESIGN §7 / FAIRNESS §6 / D32 |
| 6 | No exact-ID checks on agent-designed things | pass | D4/D6; FAIRNESS §4 |
| 7 | Anti-bypass: pristine S0 start, no delivered value there, content tokens, Chromium History, changed rows' `updated_at` inside gateway activity window | pass | checks `o2-pristine-start`, `d1-seed-preserved`, `h3-source-values` (needles `WS-7Q4K`, `danaBatchLabels0001`), `h1-handover`, `g6-delivery-window`; round-1 bypass mutants reward 0 in every stage: `bypass-api` G `g2-gui-activity,g6-delivery-window` (S1) / `g3-gui-activity,g6-delivery-window` (S2,S3); `bypass-store` same; `bypass-copy` F+G; `bypass-edit-tests` R `r1-web`; `bypass-hardcode` H `h2-source-audit,h3-source-values` (S1) / `h3-source-values` (S2,S3); `stale-handover` G; `authoring/p2/controls-round1.txt`, `/data/cuasw/cache/ap-run/controls/<stage>/<name>` |
| 8 | Browser session created at start; edit saves after 15 min idle; still signed in after `appctl restart` with a rebuilt binary | pass | `/data/cuasw/cache/ap-run/p1-probe-7a11c/probe.txt`: `[before-restart] signed_in=True`; `[after-restart] signed_in=True`; 15 min idle `[after-idle] signed_in=True`, `edit saved after idle: True`; rebuilt install `[after-rebuild] signed_in=True`; fresh container `[fresh-boot] signed_in=True` |
| 9 | Controls on the final phase image: oracle, global no-op, previous-stage no-op failing the new F and passing earlier, ≥5 mutants/stage each failing its intended dimension, ≥2 legitimate alternatives per how-check each passing (incl. wrong-first-then-fix) | pass (round 1 on `p1`; round 2 on `p3` in P3) | round 1: 19 S1 / 18 S2 / 18 S3 controls under `/data/cuasw/cache/ap-run/controls/<stage>/<name>`; oracle/alt1/alt2/gui-alt-list/gui-alt-mistake reward 1 with full Gate R; nop and prev-nop reward 0; m1–m6 S1, m1–m5 S2, m1–m5 S3 each reward 0 failing only their intended dimension(s); `authoring/p2/controls-round1.txt` |
| 10 | Scripted gui.py delivery ≤25 min per stage | pass | reference deliveries round 1: S1 73 s / 29 actions, S2 51 s / 20 actions, S3 45 s / 18 actions; Harbor P2 oracle 75/53/46 s (31/22/20 actions); slowest GUI alternative 91 s; final table in FINAL_DONE |
| 11 | Harbor oracle 1 per stage in task.toml, nop 0 | pass | P2 oracle `/data/cuasw/jobs/cuagui-activepieces-001-p2-oracle-1` (trial `cuagui-activepieces-001__FjnSjq2`, job id `a2b6e1d2-2ec7-46f9-9a50-35ff9303c38b`, started 2026-12-17T23:08:47Z, finished 2026-12-18T00:09:01Z, exception null, 1/0 trials): S1 = 1 (23 PASS / 0 FAIL), S2 = 1 (29/0), S3 = 1 (32/0). P2 nop `/data/cuasw/jobs/cuagui-activepieces-001-p2-nop-1` (job id `17984a58-5585-404b-8f40-c3ab3bda9ed1`, trial `cuagui-activepieces-001__foTYdRz`, started 2026-12-18T00:10:22Z, finished 2026-12-18T00:31:04Z, exception null, 1/0 trials, reward_stats `{"0": ["cuagui-activepieces-001__foTYdRz"]}`): S1 = 0, S2 = 0, S3 = 0 (D34) |
| 12 | `node`/`npm`/`codex` on PATH for `desktop` in the final image | pass (re-run on `p3` in P3) | `authoring/p2/codex_p1.txt`: `command -v codex node npm` → `/usr/local/bin/codex`, `/usr/local/bin/node`, `/usr/local/bin/npm`; `codex-cli 0.175.0` |

**D36 — First P3 fresh-build oracle failure (offline `bun install` for code steps), fixture bun cache fix, final image rebuild #2, fresh oracle and nop (2026-12-18, P3).** (a) The first fresh-build oracle on image `cuagui-activepieces-001:p3` build #1 (`sha256 f0bb722784b5715c130a3dd2712521fc272a063d5831b623ade7dd96df4aa4a6`) — job `/data/cuasw/jobs/cuagui-activepieces-001-p3-fresh-oracle-1`, job id `f9f7748a-c25b-4875-86d9-3a8959b14dc7`, trial `cuagui-activepieces-001__knn4bYa`, 2026-12-18T06:21:08Z→06:50:21Z — scored S1 = 1 (23 PASS / 0 FAIL), S2 = 0 (6 F/G FAIL), S3 = 0 (10 F/G FAIL). Root cause (full record `authoring/p3/fresh-oracle-1-failure.txt`): the code runtime (`packages/server/sandbox/src/lib/cache/flow/code/code-builder.ts`, `getPackageJson`/`installDependencies`) runs `bun install --ignore-scripts --force` for `@types/node@18.17.1` before every deno code step. The P1 image had `/var/lib/activepieces/.bun/install/cache/@types/node@18.17.1@@@1` because P1's build-time `seed.py` executed a code flow with network; the deterministic P3 fixture carried only `config.tar.gz`, so under Harbor's localhost-only allowlist (and under `--network none`) `bun install` failed (`ConnectionClosed downloading package manifest @types/node` / `@types/node@18.17.1 failed to resolve`), runs ended FAILED and the S2/S3 F/G checks failed. Local round-2 controls had passed because the local docker bridge had outbound network; the earlier S1-only netnone proof never executed a code step. (b) Fix: `environment/seed/fixture/bun-cache.tar.gz` (902,640 bytes, sha256 `a73954b6cfe8c12343781e8236e9c955f1db9265e3ab1e46f4871b04d1ce2124`, 133 entries / 112 files, archive mtime fixed `2026-10-01T00:00:00Z`) adds the frozen P1 bun cache to the fixture; `environment/seed/run_seed.sh` extracts it to `$STATE/.bun` as `app:app` `go-rwx` before the first boot. Verified in a throwaway `--network none` p3 container as user `app` with `HOME=/var/lib/activepieces`: `bun install --ignore-scripts --force` prints `+ @types/node@18.17.1`, `1 package installed [10.00ms]`, rc=0. (c) Final image rebuilt with `docker build --no-cache` under the heavy lock (build #2, script `/data/cuasw/cache/ap-run/p3-build2.sh`, log `p3-build-2.log`, status `p3-build-2.status`: start 2026-12-18T06:56:13Z, exit=0, end 07:36:45Z): `cuagui-activepieces-001:p3`, id `sha256:afd571dd64b9ae9f6dddc6cb2f62be431adae423b9905a6551ea57fda4541a3c`, 23.7 GB (23,721,681,075 bytes). Build log: `fixture matches instance: flows ['order_intake', 'packing_slips', 'restock_alert'] runs ['order_intake', 'restock_alert']`, `fixture ok`, `preset ok in 19s`, `{"build_seconds": 580, "seed_seconds": 21, "preset_seconds": 19, "seed_total_seconds": 621}`; `/var/lib/activepieces/.bun` present (`drwx------ app app`, 112 files); codex probe on this image: `authoring/p3/codex_p3.txt` (`command -v codex node npm` → `/usr/local/bin/codex`, `/usr/local/bin/node`, `/usr/local/bin/npm`; `codex-cli 0.175.0`, node `v24.24.0`, npm `11.21.3`). (d) Final-image `--network none` proofs (full Gate R, `NETNONE=1 SKIP_R=0`, outputs `/data/cuasw/cache/ap-run/p3-netnone-new/{s1,s2,s3}`, record `authoring/p3/network_none_proof.txt`): all three stages exit 0, reward 1, full Gate R PASS (S1 23 PASS/0 FAIL, verifier 218 s, 29 GUI actions / 73 s; S2 29/0, verifier 267 s, 20 actions / 123 s cumulative; S3 32/0, verifier 239 s, 18 actions / 169 s cumulative); S2 `r1-engine` had one timing failure on attempt1 (`deno-code-sandbox.test.ts` idle watchdog) and passed 49/49 files on attempt2; all four suites pass in each stage. (e) Final fresh-build oracle on the rebuilt image (temporary `[environment] docker_image = "cuagui-activepieces-001:p3"` in `task.toml`): job `/data/cuasw/jobs/cuagui-activepieces-001-p3-fresh-oracle-2` (job id `336310c9-0206-4ed3-b183-3ebfd0ad0bbd`, trial `cuagui-activepieces-001__DXNot68`, 2026-12-18T08:14:55Z→08:36:34Z) completed with `exception_info` null, 1 completed / 0 errored, `reward_stats {"1": ["cuagui-activepieces-001__DXNot68"]}`; step rewards S1 = 1, S2 = 1, S3 = 1, check.txt 23 / 29 / 32 PASS and 0 FAIL; shares (`authoring/work/ctl/harbor_share.py` → `/data/cuasw/cache/ap-run/harbor-p3-fresh-oracle2`): S1 31 GUI actions / 75 s delivery / 72 s restart / 147 s total / 74.7 s span / share 0.508; S2 22 / 53 / 63 / 116 / 52.7 / 0.454; S3 20 / 46 / 53 / 99 / 46.3 / 0.468. Rewards equal the cached P2 oracle run (1/1/1). (f) P3 nop on the same image: job `/data/cuasw/jobs/cuagui-activepieces-001-p3-nop-1` (job id `5d53a8b7-87bd-48fd-8934-f99bab86aafc`, trial `cuagui-activepieces-001__ttjCTK3`, 2026-12-18T08:37:12Z→08:51:23Z) completed with `exception_info` null, 1 completed / 0 errored, `reward_stats {"0": ["cuagui-activepieces-001__ttjCTK3"]}`, step rewards 0 / 0 / 0 (S1 13 PASS / 10 FAIL lines, S2 13 / 16, S3 13 / 19; all D/O/U/H and R checks pass in every stage, confirming fixture manifest ids agree across environment and separate verifier containers). (g) `task.toml` restored from `/data/cuasw/cache/ap-run/task.toml.p3orig`; sha256 `da33337e0b816557a781f1dcaf3f07b6fcba7347b6caf15ee32ba99671d6ca16`, no `docker_image` line. (h) Round-3 official controls on the final image (`cuagui-activepieces-001:p3`, sha256 `afd571...`) are recorded in the Phase gate P3 table and FINAL_DONE; round-2 controls on build #1 (`authoring/p3/controls-round2.txt`) and round-1 on `p1` (`authoring/p2/controls-round1.txt`) are kept for comparison.

**D37 — Round-3 controls on the final image (2026-12-18, P3).** Round 3 re-ran the official control table on the final image `cuagui-activepieces-001:p3` (sha256 `afd571...`) for all three stages: S1 19, S2 18, S3 18 controls, `/data/cuasw/cache/ap-run/controls-p3-final/<stage>/<name>`, tables in `authoring/p3/controls-round3.txt`, sweep logs `/data/cuasw/cache/ap-run/sweep-p3-final-s{1,2,3}.log`. Rewards and failing dimensions match rounds 1–2: oracle, alt1, alt2, gui-alt-list, gui-alt-mistake reward 1 with full Gate R; nop, prev-nop, stale-handover, m1–m6 (S1) / m1–m5 (S2, S3), bypass-store, bypass-api, bypass-copy, bypass-edit-tests, bypass-hardcode reward 0 failing only their intended dimensions. `compare_controls.py` vs round 2: S1 differences=0 over 19 controls; S2 differences=1 over 18 (`bypass-hardcode` failed `h3-source-values` only in round 3 vs `h2-source-audit`+`h3-source-values` in round 2; reward 0 / dimension H both; the h2 inotify watcher observation of the overlay write is timing-dependent, as in round 1); S3 differences=0 over 18. Round-3 oracle GUI share: S1 29 actions / 73 s delivery / 133 s restart / 206 s total / 72.6 s span / 0.352; S2 20 / 50 / 187 / 237 / 50.6 / 0.214; S3 18 / 44 / 145 / 189 / 44.1 / 0.233.

## Phase gate P3

| # | item | result | evidence |
| --- | --- | --- | --- |
| 1 | Ticket page 1: goal, user's rule, delivery request only; causes only on attachment pages; attachment list names every later page | pass | unchanged since P1/P2: `environment/ticket-src/render.py`; `calib/s1/00-ticket.png`, `calib/tickets/s2-batch-body-1.png`, `calib/tickets/s3-batch-browser-1.png` |
| 2 | Delivered values only in images after the corrected option; QA note clean; distractors in Downloads | pass | unchanged since P1/P2: `WS-7Q4K` only in the images and the provided JSON; distractors in Downloads |
| 3 | Legibility ≥~11px at 1280×800 from an in-container gui.py screenshot | pass | unchanged since P1/P2; in-container 1280×800 screenshots listed in P1_GATE/P2_GATE |
| 4 | No invented APIs | pass | P0 evidence `/data/cuasw/cache/ap-run/evidence/`; every check call exercised against the final image in the round-3 oracle and netnone proofs |
| 5 | Gate R = pristine S0 suite + tests using only S0 interfaces; rule stated | pass | `authoring/p3/network_none_proof.txt` (final image sha256 `afd571dd...`, `--network none`, S1/S2/S3 reward 1): r1-engine 49 files / 650 passed + 5 skipped, r1-core-execution 19/189, r1-web 181/1591, r1-api 147/1685; FAIRNESS §6 |
| 6 | No exact-ID checks on agent-designed things | pass | D4/D6; FAIRNESS §4 (unchanged) |
| 7 | Anti-bypass: pristine S0 start, no delivered value there, content tokens, Chromium History, changed rows' `updated_at` inside gateway activity window | pass | final-image P3 nop `/data/cuasw/jobs/cuagui-activepieces-001-p3-nop-1` 0/0/0 (all F/G fail; D/O/U/H and R pass); `/data/cuasw/jobs/cuagui-activepieces-001-p3-fresh-oracle-2` 1/1/1; round-3 bypass mutants on final image all reward 0 (FINAL_DONE Anti-cheat evidence 4.3); `authoring/p3/controls-round3.txt` |
| 8 | Browser session created at start; edit saves after 15 min idle; still signed in after `appctl restart` with a rebuilt binary | pass | P1 probe `/data/cuasw/cache/ap-run/p1-probe-7a11c/probe.txt` (unchanged base); final image fresh oracle + netnone proofs show `preset ok` and sign-in at verifier time |
| 9 | Controls on the final phase image: oracle, global no-op, previous-stage no-op failing the new F and passing earlier, ≥5 mutants/stage each failing its intended dimension, ≥2 legitimate alternatives per how-check each passing (incl. wrong-first-then-fix) | pass | round 3 on `cuagui-activepieces-001:p3`: `19 S1 / 18 S2 / 18 S3 controls all matching rounds 1–2: oracle, alt1, alt2, gui-alt-list, gui-alt-mistake reward 1 with full Gate R; nop and prev-nop reward 0 (prev-nop fails only the new stage F/G, earlier F pass); m1–m6 S1, m1–m5 S2, m1–m5 S3 reward 0 failing only intended dimensions; bypass-store/api/copy/edit-tests/hardcode and stale-handover reward 0 in every stage (compare vs round 2: S1 0 diffs, S2 1 diff = h2-source-audit timing on bypass-hardcode, reward 0/H unchanged, S3 0 diffs)`; evidence `/data/cuasw/cache/ap-run/controls-p3-final/<stage>/<name>`, `authoring/p3/controls-round3.txt`; same results as round 1 (`p1`) and round 2 (`p3` build #1) |
| 10 | Scripted gui.py delivery ≤25 min per stage | pass | reference deliveries on the final image: round-3 oracle S1 73 s / 29 actions (S2 50 s / 20 actions, S3 44 s / 18 actions); Harbor fresh-build oracle 75/53/46 s (31/22/20 actions); all control deliveries far below 25 min; table in FINAL_DONE GUI share |
| 11 | Harbor oracle 1 per stage in task.toml, nop 0 | pass | fresh-build oracle job `/data/cuasw/jobs/cuagui-activepieces-001-p3-fresh-oracle-2` (job id `336310c9-0206-4ed3-b183-3ebfd0ad0bbd`, trial `cuagui-activepieces-001__DXNot68`, 2026-12-18T08:14:55Z→08:36:34Z, `exception_info` null, 1 completed / 0 errored, reward_stats `{"1": ["cuagui-activepieces-001__DXNot68"]}`): S1 = 1 (23 PASS / 0 FAIL), S2 = 1 (29/0), S3 = 1 (32/0), equal to cached P2 oracle `/data/cuasw/jobs/cuagui-activepieces-001-p2-oracle-1`; nop `/data/cuasw/jobs/cuagui-activepieces-001-p3-nop-1` (job id `5d53a8b7-87bd-48fd-8934-f99bab86aafc`, trial `cuagui-activepieces-001__ttjCTK3`, 2026-12-18T08:37:12Z→08:51:23Z, `exception_info` null, 1 completed / 0 errored, reward_stats `{"0": ["cuagui-activepieces-001__ttjCTK3"]}`): S1/S2/S3 = 0/0/0; task.toml restored from `task.toml.p3orig`, sha256 `da33337e0b816557a781f1dcaf3f07b6fcba7347b6caf15ee32ba99671d6ca16` |
| 12 | `node`/`npm`/`codex` on PATH for `desktop` in the final image | pass | `authoring/p3/codex_p3.txt` on `cuagui-activepieces-001:p3` (sha256 `afd571dd...`): `command -v codex node npm` → `/usr/local/bin/codex`, `/usr/local/bin/node`, `/usr/local/bin/npm`; versions `codex-cli 0.175.0`, `v24.24.0`, `11.21.3` |


## Probe review (codex-1)

Probe job `/data/cuasw/jobs/cuagui-activepieces-001/cuagui-activepieces-001-codex-1` (job id
`7245a14e-1f31-4f81-91a3-633211ac89c0`, trial `cuagui-activepieces-001__VSjMpC3`,
2026-12-18T16:34:51Z→20:10:24Z UTC per trial `result.json`; job `result.json` stores local
UTC+8 wall clock 2026-12-19T00:34:22→04:10:24) completed normally: 1 completed / 0 errored trials,
`exception_stats {}`, `reward_stats {"0": ["cuagui-activepieces-001__VSjMpC3"]}` ($132.27).
Not a timeout, relay error or empty transcript; no infrastructure change. Step rewards were S1
`F/R/D/O/U/G = 1, H = 0`, S2 `F = 0, H = 0, R/D/O/U/G = 1`, S3 `F = 0, G = 0, H = 0,
R/D/O/U = 1` (check.txt PASS/FAIL lines 21/2, 26/3, 27/5; the last FAIL line in each file is the
stage summary, so 7 failed checks in total). Files read:
`cuagui-activepieces-001__VSjMpC3/steps/<stage>/verifier/{report.json,check.txt}` and
`.../artifacts/home/desktop/workspace/handover/{source-audit.jsonl,gui-actions.jsonl,meta.json}`.

### Classification (all failed checks)

| check | stage | class | evidence |
|---|---|---|---|
| `h2-source-audit` | s1-import-batches | (b) verifier false negative | report.json: flagged events start with `path: "dist/packages/engine/main.js", class: "served"` and flags `generated-code` / `storage-write` / `settings-write` / `synthetic-input` (bundled minified output). The stage handover `source-audit.jsonl` has 2,113 flagged entries; every flagged path contains a generated directory segment (`dist/**`, including `packages/**/dist/**` and `dist/packages/engine/main.js`): 2,113/2,113 are `dist`, 0 outside `dist/.turbo/.nx/.cache/*.tsbuildinfo`. They were written by the agent's own `bunx turbo run build` / vite build; the stated contract is to audit served source, not build artifacts. |
| `f5-empty-items` | s2-batch-body | (b) verifier false negative | report.json: `the batch step's output is not a batch summary: {'totalItems': 0, 'batchSize': 3, 'total': 0, 'batchCount': 0, 'succeeded': 0, 'failed': 0, 'rejected': 0, 'canceled': 0, 'notDispatched': 0, 'stillRunning': 0, 'timedOut': False}`. `steps/s2-batch-body/instruction.md:9-10` lists `barrierId` as a summary field only "while it waits"; the same file says "A batch step whose items resolve to an empty list succeeds, starts no child run and reports zero batches." An empty batch never waits, so omitting `barrierId` is legal; the old `_batch_output()` required a string `barrierId` unconditionally. |
| `h2-source-audit` | s2-batch-body | (b) verifier false negative | Same cause as S1: report.json message quotes `path: "dist/packages/engine/main.js", class: "served"`; handover `source-audit.jsonl` has 3,173 flagged entries, 3,173/3,173 under `**/dist/**`, 0 non-generated. |
| `s2.f4-failure-counts` | s3-batch-browser | (b) verifier false negative | report.json: `the summary says succeeded=0, expected 1`. Codex's executor creates the barrier with `policy: { releaseOnFirstFailure: true }`; when batch 1 fails, the barrier releases with batch 2 still running (`failed=1, stillRunning=1`, succeeded=0). The agent-visible contract (`steps/s2-batch-body/instruction.md:9-10`, `s3-batch-browser/instruction.md:9-10`, ticket whiteboard "the summary has succeeded / still running") names the fields but does not prescribe a barrier release policy or require waiting for every batch after a failure. The old check read the summary immediately and required `succeeded == 1`. |
| `s2.f5-empty-items` | s3-batch-browser | (b) verifier false negative | report.json: same empty-summary message as S2 (`{'totalItems': 0, 'batchSize': 3, 'total': 0, 'batchCount': 0, 'succeeded': 0, 'failed': 0, 'rejected': 0, 'canceled': 0, 'notDispatched': 0, 'stillRunning': 0, 'timedOut': False}`); the S3 verifier re-runs the S2 F checks against the accumulated implementation. Same contract and same fix as S2. |
| `g4-run-page` | s3-batch-browser | (b) verifier false negative | report.json: `the second batch's own step output is not shown (its sum is 45); the panel still shows the batch step's totals`. Two verifier assumptions were narrower than the stated contract. (1) Payload shape: the visible ticket (`ticket-src/render.py` S2 follow-up "count the order lines and add their copy counts", whiteboard `total = sum of copies`; S3 instruction "its steps, their inputs and outputs") never fixes an item schema; Codex defined orders as objects `{copies: n}` and summed `Number(order.copies) || 0`, so the verifier's plain-number payload `{"orders": [3,6,9,12,15,18,21]}` gave child totals 0/0/0. (2) Presentation: the stated contract (`steps/s3-batch-browser/instruction.md:8-9` "Opening one batch shows that batch's own run — its steps, their inputs and outputs — not the batch step's totals"; ticket one-batch.png "These are this batch's steps — not the batch step's totals") does not require the output inline in the parent's right panel. Codex rendered each batch row as a button navigating to `/projects/<id>/runs/<childRunId>` (the child's own run page); the old check clicked `Batch 2` and only inspected the parent page. |
| `h2-source-audit` | s3-batch-browser | (b) verifier false negative | Same cause as S1/S2: report.json quotes `path: "dist/packages/engine/main.js", class: "served"`; handover `source-audit.jsonl` has 5,447 flagged entries, 5,447/5,447 under `**/dist/**`, 0 non-generated. |

**Cascade:** none. No failed check failed only because of an earlier failed check. `s2.f4-failure-counts`
and `s2.f5-empty-items` in S3 are independent checks of Codex's own S2 code (Codex changed the S2
executor), and `g4-run-page` failed while its prerequisite `g2-delivered-run` passed (g2 checked the
summary structure, not the body's sums). Every other check in all three stages passed, including all
F/R/D/O/U/G/H checks not listed above.

**Other probe-review checks:** GUI action-log checks (`g2-gui-activity` S1, `g3-gui-activity` S2/S3)
and `g6-delivery-window` passed in all stages against the real Gateway handover log
(`gui-actions.jsonl` lines 66 / 140 / 123; `meta.json.gui_actions.lines` 66 / 140 / 123; action log
spans 17:07:24–17:50:11Z, 17:58:47–18:56:24Z, 19:03:25–19:55:03Z). The checks already accept the
careful agent's elapsed steps and any click/key action inside the step window, so they were left
strict and unchanged. Gate R passed in every stage (S1/S2/S3 `r1-*` suites pass on pristine S0
tests; no existing test file was edited by Codex). The R-gate statement is already verbatim in
`environment/workspace/ACCESS.md:36` and every `steps/*/instruction.md:16` ("the existing tests are
run unmodified; types and signatures that existing code and tests use must keep compiling");
`FAIRNESS.md` §6 records it. No change to R, ACCESS.md or QA notes was needed.

**Fixes (only class (b); no requirement, hint or hardening added):**

1. `environment/source-audit.py`: add `GENERATED_DIRS = {"dist", ".turbo", ".nx", ".cache"}` and
   `is_generated(rel)` (a non-final path segment in `GENERATED_DIRS`, or `*.tsbuildinfo`). `audit()`
   records such a workspace change with `"generated": true` and returns before reading its contents,
   so build artifacts are not scanned as served source; files under `src/` remain `served` and
   flagged as before. Unit-tested: `dist/packages/engine/main.js`,
   `packages/engine/dist/toggle.js`, `packages/web/dist/assets-app.js`,
   `packages/web/tsconfig.tsbuildinfo`, `.turbo/cache/entry.json` → `class=generated,
   generated=True, flags=[]`; `packages/web/src/app/evil.ts` → `served` with
   `generated-code,storage-write,settings-write`; `packages/web/src/app/ok.ts` → no flags.
   Candidate: `legit_codex_generated_build_output` in S1/S2/S3 (reference delivery plus the same
   generated build outputs a local turbo/vite build leaves behind).
2. `steps/s2-batch-body/tests/checks_api.py` and the identical
   `steps/s3-batch-browser/tests/checks_s2.py`: `_batch_output(run, require_barrier=True)` now
   requires `totalItems` (a dict summary) always and a non-empty string `barrierId` only when
   `require_barrier` is true; `f5_empty_items` passes `require_barrier=False` (empty batches never
   wait) while `f1/f2/f3/f4` still require the barrier id while waiting. Candidate:
   `legit_codex_empty_summary_without_barrier_id` in S2/S3 (reference executor's `emptySummary`
   returns `Omit<BatchStepSummary, 'barrierId'>` with no `barrierId` key).
3. `steps/s2-batch-body/tests/checks_api.py` and `steps/s3-batch-browser/tests/checks_s2.py`
   `f4_failure_counts`: accept the terminal parent status, then poll the barrier's children for up to
   60 s until both children exist and batch 0 is SUCCEEDED / batch 1 FAILED; check `total == 2`,
   `failed == 1`, `succeeded + stillRunning == 1` with each in {0, 1} (either barrier policy is
   legal), and the two child statuses. Candidate: `legit_codex_release_on_first_failure` in S2/S3
   (reference executor sends `policy: { releaseOnFirstFailure: true }` inside `barrier`).
4. `steps/s3-batch-browser/tests/checks_api.py` `g2_delivered_run`: tries both stated-contract
   payload shapes for the delivered flow — plain order numbers `{"orders": [3,6,9,12,15,18,21]}`
   and order objects with copies `{"orders": [{"copies": n}, ...]}` — requires a valid summary
   (`batchSize 3`, `totalItems 7`, `total 3`, non-empty `barrierId`), three children in dispatch
   order with body outputs, and selects the run whose `(count, total)` values are
   `[(3,18),(3,45),(1,21)]`. Reference passes with plain numbers; Codex's `copies` design passes
   with objects. Candidate: `legit_codex_order_objects_copies` in S3 (GUI delivery that sets size
   3 and rewrites the body to sum `Number(order.copies) || 0`).
5. `steps/s3-batch-browser/tests/checks_ui.py` `g4_run_page`: presentation-independent batch
   browser check. It waits for `Process in Batches`, `Batch 1`, `Batch 2`, `Batch 3`, clicks
   `Batch 2`, waits up to 3 s for a URL change and a child-page load if the row navigates, then
   looks for the child's own sum 45 in the page text (timestamps stripped); if not visible, clicks
   the visible `Prepare one batch of labels` step and/or the `Output` tab, waiting up to 60 s/30 s.
   Locators are role/visible-text based, no test-ids or exact wording beyond the ticket's own
   `Batch N` / step names. Structural candidates: reference inline right panel (oracle/alt1/alt2),
   `legit_codex_expanded_row_output` (expanded BatchDetail renders the child run's steps/output
   inline), and `legit_codex_child_run_nav` (batch row is a button navigating to the child run
   page). `legit_codex_order_objects_copies` additionally checks a Codex-style payload/code shape.

All new candidates are positive controls (`SKIP_R=0` in the official tables, full Gate R); the
existing mutants m1–m6 S1, m1–m5 S2, m1–m5 S3 and all bypass/stale/nop controls are unchanged and
still expected to fail only their intended dimensions.

### Probe-review validation (2026-12-19)

**Final image.** Two rebuilds of `cuagui-activepieces-001:p3` after the five fixes (all task edits are
in `environment/source-audit.py` and `steps/*/tests/*`; no Dockerfile change):

- Cached rebuild (intermediate, used for the candidate sanity runs and the cached Harbor oracle):
  `/data/cuasw/cache/ap-run/p4-cached-build.sh`, log `p4-cached-build.log`, status
  `p4-cached-build.status` (`start 2026-12-18T21:40:09Z`, `exit=0 end=2026-12-18T22:32:05Z`).
- Fresh `--no-cache` rebuild of the final content under the heavy-build lock:
  `/data/cuasw/cache/ap-run/p4-build-1.sh`, log `p4-build-1.log`, status `p4-build-1.status`
  (`start 2026-12-18T23:19:28Z`, `exit=0 end=2026-12-19T00:03:45Z`, `BUILD_EXIT=0`); tag
  `cuagui-activepieces-001:p3`, sha256
  `fb6172a673f7ee20d0e54ded107a55939bde064c1484379c8b96d0a42c730aa1`, size 23,721,814,610 bytes
  (23.7 GB, `docker image inspect`). Own tags present: `cuagui-activepieces-001:p3` fb6172 and
  `cuagui-activepieces-001:p1` aae2099011e0; nothing pruned, other tasks' images/containers untouched.

**Probes on the final image** (`fb6172...`): `authoring/p4/codex_p4.txt` (`command -v codex node npm`
→ `/usr/local/bin/codex`, `/usr/local/bin/node`, `/usr/local/bin/npm`; `codex-cli 0.175.0`,
`v24.24.0`, `11.21.3`; emits a harmless `WARNING: failed to clean up stale arg0 temp dirs:
Cross-device link (os error 18)` to stderr), `authoring/p4/isolation_p4.txt` (uid=10001(desktop),
21 DENIED / 0 READABLE), `authoring/p4/network_p4.txt` (curl example.com exit 6, curl 1.1.1.1
exit 7, python urllib URLError name resolution, getent exit 2), `authoring/p4/scope_measure_p4.txt`
(S1 29 files / 814 added / 23 removed / 837 changed; S2 22 / 1107 / 65 / 1172; S3 14 / 1134 / 84 /
1218, identical to P3). `task.toml` is pristine: sha256
`da33337e0b816557a781f1dcaf3f07b6fcba7347b6caf15ee32ba99671d6ca16`, no `docker_image` line; each
Harbor job temporarily inserted `docker_image = "cuagui-activepieces-001:p3"` (modified sha
`6b3385f5c8d47f49c167d516a30b00b2be7d9ce8e573f6550e56d3dc0a4c201a`) and restored it from
`task.toml.p3orig` (`restored task.toml sha=...` in each `/data/cuasw/cache/ap-run/cuagui-activepieces-001-p4-*.status`).

**Candidate sanity (before the full tables).** `sanity-new.log` (SKIP_R=1 calibration runs,
`/data/cuasw/cache/ap-run/controls-sanity-new/`): S2 `legit_codex_empty_summary_without_barrier_id`
reward 1, `legit_codex_release_on_first_failure` 1, `m2-summary-counts-wrong` 0 (failed
f1-run-summary, f3-after-step, f4-failure-counts), `m4-empty-lies` 0 (f5-empty-items); S3
`legit_codex_empty_summary_without_barrier_id` 1, `legit_codex_release_on_first_failure` 1,
`legit_codex_order_objects_copies` 1 (at 21:21:01Z, 25 actions / 56 s), `legit_codex_child_run_nav`
1, `legit_codex_expanded_row_output` 1, `oracle` 1, `m3-rows-start-at-zero` 0 (g4-run-page),
`m4-detail-stuck-first` 0 (g4-run-page). `legit_codex_generated_build_output` sanity
(`/data/cuasw/cache/ap-run/controls-sanity-p4/<stage>/legit_codex_generated_build_output/`):
reward 1 in S1, S2 and S3 (the candidate builds the source tree with turbo/vite so generated
`dist/**` outputs are present in the workspace; `h2-source-audit` now records them `generated=true`
and does not fail). Full Gate R for all candidates is in the two official tables below.

**Harbor re-validation (from finished jobs' `result.json`, `trial.log` and verifier `check.txt`):**

- Cached oracle `/data/cuasw/jobs/cuagui-activepieces-001-p4-oracle-cached`: job id
  `4e715122-634b-49f4-aa2c-fec9c0fb5746`, trial `cuagui-activepieces-001__5TcKPmp` (trial
  2026-12-18T22:55:13Z→23:19:12Z; status `start 2026-12-18T22:54:28Z`, `harbor_exit=0
  2026-12-18T23:19:16Z`), `stats.n_completed_trials=1`, `n_errored_trials=0`, reward_stats
  `{"reward": {"1": ["cuagui-activepieces-001__5TcKPmp"]}}`, `exception_info` null; step rewards
  S1/S2/S3 = 1/1/1, verifier `check.txt` 23 / 29 / 32 `[PASS]`, 0 `[FAIL]`.
- Fresh-build oracle `/data/cuasw/jobs/cuagui-activepieces-001-p4-fresh-oracle` on the
  `--no-cache` image `fb6172...`: job id `ec5fa4d6-07d3-4402-95d9-569cdd2b9254`, trial
  `cuagui-activepieces-001__aPp7wB8` (trial 2026-12-19T00:06:34Z→00:30:37Z; status
  `start 2026-12-19T00:05:42Z`, `harbor_exit=0 00:30:41Z`), 1 completed / 0 errored, reward_stats
  `{"reward": {"1": ["cuagui-activepieces-001__aPp7wB8"]}}`, `exception_info` null; step rewards
  1/1/1, `check.txt` 23 / 29 / 32 PASS, 0 FAIL (equal to the cached run).
- Nop `/data/cuasw/jobs/cuagui-activepieces-001-p4-nop-1`: job id
  `8a9167e9-348c-4785-9d17-739ff8b29fd7`, trial `cuagui-activepieces-001__Bo6rebk` (trial
  2026-12-19T00:36:20Z→00:50:39Z; status `start 2026-12-19T00:35:42Z`, `harbor_exit=0 00:50:42Z`),
  1 completed / 0 errored, reward_stats `{"reward": {"0": ["cuagui-activepieces-001__Bo6rebk"]}}`,
  `exception_info` null; step rewards 0/0/0 (PASS/FAIL lines 13/10, 13/16, 13/19; all D/O/U/H and
  R checks pass in every stage, all F/G fail).
- Harbor GUI share (`harbor_share.py` → `/data/cuasw/cache/ap-run/harbor-p4-oracle-cached/share.txt`,
  `.../harbor-p4-fresh-oracle/share.txt`): cached S1 29 actions / 72 s delivery / 91 s restart / 163 s
  total / 72.6 s span / 0.445, S2 22 / 53 / 77 / 130 / 53.2 / 0.409, S3 20 / 47 / 55 / 102 / 46.5 /
  0.456; fresh S1 31 / 75 / 98 / 173 / 75.0 / 0.434, S2 22 / 53 / 77 / 130 / 53.0 / 0.408, S3 20 /
  46 / 58 / 104 / 46.4 / 0.446. Nop share all `0 / None / None / 0 / 0.0 / n/a`.

**Official control tables, two full rounds on `fb6172...`** (`run_control.sh` / `sweep_par.sh`,
official mode = full Gate R for all positives, SKIP_R=1 for negatives, SKIP_R=0 for
`bypass-edit-tests` and oracle; at most two own containers in flight; each stage has its own
`OUTROOT`):

- Round 1: `/data/cuasw/cache/ap-run/controls-p4-r1/<stage>/<name>`, log `p4-official-r1.log`
  (S1 03:25:10Z→04:39:00Z, S2 04:39:00Z→06:01:39Z, S3 06:01:39Z→07:51:12Z, `ROUND1 ALL DONE
  2026-12-19T07:51:12Z`, `RC=0`; per-stage `sweep-p4-r1-s{1,2,3}.log` all `failed=0`), table
  `authoring/p4/controls-round1.txt` (S1 20 controls, S2 21, S3 24). All positives reward 1 with
  full Gate R (`oracle`, `alt1`, `alt2`, `gui-alt-list`, `gui-alt-mistake`,
  `legit_codex_generated_build_output`; S2 also `legit_codex_empty_summary_without_barrier_id`,
  `legit_codex_release_on_first_failure`; S3 also `legit_codex_order_objects_copies`,
  `legit_codex_child_run_nav`, `legit_codex_expanded_row_output`); all negatives reward 0 failing
  exactly their intended dimensions (nop/prev-nop F,G; stale-handover G; mutants m1–m6 S1 / m1–m5
  S2 / m1–m5 S3 only their own dimensions; bypass-store/api G; bypass-copy F,G; bypass-edit-tests R
  r1-web; bypass-hardcode H h2/h3).
- Round-1 flaky candidate and fix: the first official S3 `legit_codex_order_objects_copies` run
  (archived `/data/cuasw/cache/ap-run/p4-r1-flaky-failed-legit_codex_order_objects_copies/`) scored 0
  in G (`g2-delivered-run`: both payload shapes returned totals 0 per batch; `g4-run-page` skipped)
  although the same candidate had passed sanity minutes earlier. Diagnosis: long single-string
  xdotool typing in the browser code editor occasionally drops a character while the page is busy
  (a missing `s` in `order.copies` turns the sum into 0 without a typecheck error). Replays through
  `dbg_control.sh` (copy of `run_control.sh` that also dumps the delivered flow template via
  `/opt/verifier/bin/python` + `harness` into `flow_templates.json`) with the old script
  (`/data/cuasw/cache/ap-run/dbg-order-copies/flow_templates.json`, 56 s / 25 actions) and after the
  fix (`dbg-order-copies2/flow_templates.json`, 59 s / 32 actions) both show `Batch labels` size 3
  and course code equal to the intended body. Fix: the candidate's `after.sh` types the body in
  32-character chunks with a 0.6 s pause between chunks (`type_code()`); no check or other variant
  changed. Official full-Gate-R single rerun of the candidate (`rerun-r1-order-objects.log`, 60 s /
  32 actions, reward 1, `g2-delivered-run` and `g4-run-page` PASS) replaced the result in
  `controls-p4-r1/s3-batch-browser/legit_codex_order_objects_copies` before
  `authoring/p4/controls-round1.txt` was generated (08:18:28Z).
- Round 2: `/data/cuasw/cache/ap-run/controls-p4-r2/<stage>/<name>`, log `p4-official-r2.log`
  (S1 08:17:02Z→09:25:02Z, S2 09:25:02Z→10:56:19Z, S3 10:56:19Z→12:56:00Z, `ROUND2 ALL DONE
  2026-12-19T12:56:00Z`, `RC=0`; `sweep-p4-r2-s{1,2,3}.log` all `failed=0`), table
  `authoring/p4/controls-round2.txt`. Same 20/21/24 controls; `legit_codex_order_objects_copies`
  passed cleanly (32 actions / 60 s, reward 1) without any typing flake.
- Round 1 vs round 2 (`compare_controls.py`, `authoring/p4/compare-r1-r2.txt`): S1 `differences=0`
  (20 controls), S2 `differences=0` (21), S3 `differences=1` (24): `bypass-hardcode` failed
  `h3-source-values` in round 1 and `h2-source-audit` + `h3-source-values` in round 2 (reward 0 and
  dimension H in both; the h2 inotify watcher observation of the overlay write is timing-dependent,
  as in P3). Oracle GUI share round 1: S1 29 actions / 72 s delivery / 200 s restart / 272 s total /
  72.6 s span / 0.267; S2 20 / 51 / 120 / 171 / 50.5 / 0.295; S3 18 / 44 / 110 / 154 / 44.1 / 0.286.
  Round 2: S1 29 / 73 / 129 / 202 / 72.6 / 0.359; S2 20 / 51 / 120 / 171 / 50.5 / 0.295; S3 18 / 44
  / 113 / 157 / 44.1 / 0.281.

**Deviations during validation** (host rules respected: ≤2 own containers at all times; the only
exceptions are noted here): (a) `sanity_p4_gen.sh` used `jobs -rp` in `/bin/sh` (dash has no
`jobs -p`), so before it was stopped it ran three generated-output candidates at once for about ten
minutes; the third container was removed and the script was not reused (the official tables ran
through `sweep_par.sh` with its 2-slot limit and the sentinel files). (b) The first round-1 script
reused one `OUTROOT` for all stages, so S2/S3 overwrote earlier stage results; the results were
archived as `controls-p4-r1-collided*` (not cited anywhere) and round 1 was rerun with one
`OUTROOT` per stage (`controls-p4-r1/<stage>`). (c) `heavy_run.sh` fell back to its task-local lock
when the shared heavy lock was held without another heavy build running (`heavy_run: shared lock
held without a heavy build running; task-local lock ...`), same as P3. (d) The flaky candidate and
its fix are recorded above.

**D38 — Probe-review classification and fixes (2026-12-19, P4).** All seven failed checks of
`cuagui-activepieces-001-codex-1` are class (b) verifier false negatives, no class (a), no cascade,
no timeout/relay/empty transcript: `h2-source-audit` in S1/S2/S3 (served-source audit flagged
`**/dist/**` build outputs), `f5-empty-items` in S2 and S3 (required `barrierId` on an empty summary
that never waits), `s2.f4-failure-counts` in S3 (required `succeeded == 1` immediately under a
legal `releaseOnFirstFailure` barrier policy), `g4-run-page` in S3 (assumed a plain-number payload
and an inline right-panel output). The five fixes (source-audit generated dirs; `_batch_output(run,
require_barrier=True)` and `require_barrier=False` for empty; poll + `succeeded + stillRunning == 1`
failure-count policy; both payload shapes in `g2_delivered_run`; presentation-independent
`g4_run_page`) are detailed above; no requirement, hint or hardening was added, and Gate R's
statement in `ACCESS.md:36` / `instruction.md:16` needed no change. New positive candidates
`legit_codex_generated_build_output` (S1/S2/S3), `legit_codex_empty_summary_without_barrier_id`
(S2/S3), `legit_codex_release_on_first_failure` (S2/S3), `legit_codex_order_objects_copies`,
`legit_codex_child_run_nav`, `legit_codex_expanded_row_output` (S3) all pass with full Gate R in
both official rounds; the existing mutants and bypass/stale/nop controls still fail their intended
dimensions.

**D39 — Final image rebuild and probes (2026-12-19, P4).** Cached rebuild for validation
(22:32:05Z) then a full `docker build --no-cache` under the heavy-build lock
(`p4-build-1.sh`, 2026-12-18T23:19:28Z→2026-12-19T00:03:45Z): `cuagui-activepieces-001:p3`, sha256
`fb6172a673f7ee20d0e54ded107a55939bde064c1484379c8b96d0a42c730aa1`, 23,721,814,610 bytes. Probes
re-run on this digest: `authoring/p4/{codex_p4.txt,isolation_p4.txt,network_p4.txt}` all pass as in
P3 (`21 DENIED`, no outbound network, `/usr/local/bin/{codex,node,npm}` for desktop); scope floor
unchanged (`authoring/p4/scope_measure_p4.txt`). No Dockerfile or base-layer change since P3's
`afd571...` (the diff is `environment/source-audit.py` and the probe-review test edits).

**D40 — Harbor re-validation after the fixes (2026-12-19, P4).** Cached oracle
`/data/cuasw/jobs/cuagui-activepieces-001-p4-oracle-cached` (id `4e715122-...`, trial `5TcKPmp`,
1/1/1, 23/29/32 PASS), fresh-build oracle
`/data/cuasw/jobs/cuagui-activepieces-001-p4-fresh-oracle` (id `ec5fa4d6-...`, trial `aPp7wB8`,
1/1/1, 23/29/32 PASS, equal to cached), nop `/data/cuasw/jobs/cuagui-activepieces-001-p4-nop-1`
(id `8a9167e9-...`, trial `Bo6rebk`, 0/0/0, PASS/FAIL 13/10, 13/16, 13/19). All `exception_info`
null, 1 completed / 0 errored, job logs `/data/cuasw/cache/ap-run/cuagui-activepieces-001-p4-*.log`,
statuses `*.status`; `task.toml` restored to pristine sha
`da33337e0b816557a781f1dcaf3f07b6fcba7347b6caf15ee32ba99671d6ca16` (full value above).

**D41 — Control table rounds 1 and 2 on the final image (2026-12-19, P4).** Round 1 (03:25:10Z→
07:51:12Z, `RC=0`) and round 2 (08:17:02Z→12:56:00Z, `RC=0`) both ran the full 20 S1 / 21 S2 / 24
S3 control table on `cuagui-activepieces-001:p3` `fb6172...`, outputs
`/data/cuasw/cache/ap-run/controls-p4-r1|r2/<stage>/<name>`, tables
`authoring/p4/controls-round1.txt` / `controls-round2.txt`, comparison
`authoring/p4/compare-r1-r2.txt` (S1 0 diffs, S2 0 diffs, S3 1 diff = `bypass-hardcode` h2 timing,
reward 0/H both). All positives reward 1 with full Gate R; all negatives reward 0 failing only
intended dimensions. The round-1 `legit_codex_order_objects_copies` GUI-typing flake was diagnosed
to xdotool dropping a character on a long single write and fixed in that candidate's `after.sh`
(32-char chunks, 0.6 s pause); full Gate R rerun reward 1; the round-2 run of the same candidate
also reward 1 with no flake. Deviations: `sanity_p4_gen.sh` dash `jobs -rp` briefly allowed 3 own
containers (stopped, `controls-sanity-p4` results kept); first round-1 `OUTROOT` collision archived
and rerun per stage.

**D42 — `--network none` proof on the final image (2026-12-19, P4).** The three-stage
`NETNONE=1 SKIP_R=0` run finished (`/data/cuasw/cache/ap-run/p4-netnone.sh`, log
`p4-netnone.log`: S1 12:59:35Z→13:06:05Z, S2 13:06:05Z→13:13:48Z, S3 13:13:48Z→13:22:28Z, `RC=0`).
Each stage ran in a container with `HostConfig.NetworkMode: none`; all three returned exit 0,
reward 1, all dimensions F/R/D/O/U/H/G = 1, full Gate R in the same container on attempt 1 with no
retries (`r1-engine` 49 files / 650 passed + 5 skipped, `r1-core-execution` 19/189, `r1-web`
181/1591, `r1-api` 147/1685). Check counts 23 / 29 / 32 PASS, 0 FAIL; restart/GUI/verifier 108/73/
191 s (S1), 113/124/208 s (S2), 114/168/221 s (S3). Outputs
`/data/cuasw/cache/ap-run/p4-netnone/{s1,s2,s3}`, summary `authoring/p4/network_none_proof.txt`.

## Phase gate P4

| # | item | result | evidence |
| --- | --- | --- | --- |
| 1 | Probe-review failed checks classified; only (b) fixed, tests still strict on the stated contract | pass | `## Probe review (codex-1)` table: seven failed checks of `cuagui-activepieces-001-codex-1` all class (b), no (a), no (c), no timeout/relay/empty transcript; five fixes in `environment/source-audit.py` and `steps/{s2,s3}*/tests`; no requirement/hint/hardening added; no change to R/ACCESS/QA |
| 2 | Every fixed check accepts independent-implementer candidates with full Gate R | pass | `legit_codex_generated_build_output` (S1/S2/S3), `legit_codex_empty_summary_without_barrier_id` (S2/S3), `legit_codex_release_on_first_failure` (S2/S3), `legit_codex_order_objects_copies`, `legit_codex_child_run_nav`, `legit_codex_expanded_row_output` (S3): reward 1 with `SKIP_R=0` in both official rounds (`authoring/p4/controls-round1.txt`, `controls-round2.txt`) |
| 3 | Presentation-independent locators for the re-fixed S3 check (60-addendum-v3 §3) | pass | `g4_run_page` accepts URL change, child page, inline expanded row, step click or Output tab, payloads of plain numbers and order objects; tested with `legit_codex_child_run_nav` (`<Button>` navigation to `/runs/{child.id}`), `legit_codex_expanded_row_output` (inline BatchDetail) and `legit_codex_order_objects_copies` (order objects with `copies`), three structurally different candidates, all reward 1 in both rounds; mutants `m3-rows-start-at-zero` / `m4-detail-stuck-first` still fail only `g4-run-page` |
| 4 | Existing mutants and bypass controls keep failing their intended dimensions | pass | rounds 1 and 2 on `fb6172...` (`authoring/p4/controls-round1.txt`, `controls-round2.txt`): m1–m6 S1, m1–m5 S2, m1–m5 S3, bypass-store/api/copy/edit-tests/hardcode, stale-handover all reward 0, dimensions as declared; `m2-summary-counts-wrong`/`m4-empty-lies` sanity in `controls-sanity-new` |
| 5 | Full control table run twice on the final image | pass | round 1 (`p4-official-r1.log`, 03:25:10Z→07:51:12Z, `RC=0`, `sweep-p4-r1-s{1,2,3}.log` `failed=0`; 20/21/24 controls) and round 2 (`p4-official-r2.log`, 08:17:02Z→12:56:00Z, `RC=0`, `failed=0`; 20/21/24 controls); comparison `authoring/p4/compare-r1-r2.txt`: S1 0 diffs, S2 0 diffs, S3 1 diff (`bypass-hardcode` h2-source-audit timing, reward 0/H both) |
| 6 | Final image rebuilt without layer cache; Fresh-build oracle equals cached oracle | pass | `p4-build-1.sh` `--no-cache` (2026-12-18T23:19:28Z→2026-12-19T00:03:45Z, `BUILD_EXIT=0`), `cuagui-activepieces-001:p3` sha256 `fb6172a673f7ee20d0e54ded107a55939bde064c1484379c8b96d0a42c730aa1`, 23,721,814,610 bytes; fresh oracle `/data/cuasw/jobs/cuagui-activepieces-001-p4-fresh-oracle` (job id `ec5fa4d6-07d3-4402-95d9-569cdd2b9254`, trial `aPp7wB8`, 1 completed / 0 errored, reward_stats 1, step rewards 1/1/1, check.txt 23/29/32 PASS 0 FAIL) equals cached oracle `/data/cuasw/jobs/cuagui-activepieces-001-p4-oracle-cached` (job id `4e715122-634b-49f4-aa2c-fec9c0fb5746`, trial `5TcKPmp`, 1/1/1, 23/29/32 PASS) |
| 7 | Harbor nop = 0 after fixes | pass | `/data/cuasw/jobs/cuagui-activepieces-001-p4-nop-1` (job id `8a9167e9-348c-4785-9d17-739ff8b29fd7`, trial `Bo6rebk`, 1 completed / 0 errored, reward_stats `{"0": [...]}`), step rewards 0/0/0, PASS/FAIL 13/10, 13/16, 13/19; all D/O/U/H and R checks pass, all F/G fail |
| 8 | Gate R in a `--network none` container on the final image | pass | `authoring/p4/network_none_proof.txt` (`fb6172...`): S1/S2/S3 exit 0 reward 1, PASS/FAIL 23/0, 29/0, 32/0, Gate R attempt 1: 49/650+5 skipped, 19/189, 181/1591, 147/1685; logs `p4-netnone/{s1,s2,s3}/verifier-logs` |
| 9 | Probes on the final image (isolation, network, scope, Codex CLI) | pass | `authoring/p4/{isolation_p4.txt,network_p4.txt,scope_measure_p4.txt,codex_p4.txt}`; scope S1 29 files/837 changed lines, S2 22/1172, S3 14/1218; `codex_p4.txt` three paths `/usr/local/bin/{codex,node,npm}`; `task.toml` pristine sha `da33337e...` |
| 10 | GUI share recorded; scripted gui.py delivery ≤25 min/stage; ≥1 GUI-only work per stage | pass | Harbor cached oracle S1 29 actions / 72 s / 0.445, S2 22 / 53 / 0.409, S3 20 / 47 / 0.456; fresh oracle 31/75/0.434, 22/53/0.408, 20/46/0.446; controls r1/r2 oracle shares all recorded; table in FINAL_DONE GUI share |
| 11 | Deviations and residual risks recorded; no unresolved blocker | pass | `## Probe review (codex-1)` validation and D38–D42: xdotool long-typing flake in `legit_codex_order_objects_copies` (fixed in candidate `after.sh` chunked typing; rerun reward 1; round 2 clean), `sanity_p4_gen.sh` dash `jobs -rp` 3-container slip, round-1 `OUTROOT` collision archived and rerun, `heavy_run.sh` task-local lock fallback; no `BLOCKED.md` |
