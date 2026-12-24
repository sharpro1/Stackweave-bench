# STATUS — cuagui-excalidraw-001

Living log. Newest phase at the top of §2; decisions are appended and never silently changed. Every number below is measured on this host (2026-12-15/16) with the log named; unmeasured items say "unmeasured".

- Task: `cuagui-excalidraw-001` (excalidraw/excalidraw, MIT), 4 stages + fixed S0, one container, cumulative verifier, `multi_step_reward_strategy="final"`.
- Working mode: addendum v3 §1 — run P0→P3 alone; no reviewer between phases; decide and record here.
- Authoring root: `/data/cuasw/tasks/cuagui-excalidraw-001/`.
- Upstream store: `/data/cuasw/upstream/excalidraw` (blobless clone). The chain tags `sw-s0..sw-s4` live in that clone itself; the throwaway worktree originally planned as `/data/cuasw/cache/ex-chain` was never created.
- P0 logs: `/data/cuasw/cache/ex-p0-logs/`.

## 1. Decisions (with the alternative considered)

**D1 — Chain.** Use upstream PRs #12652 (S1, inside end binding on Alt), #12768 (S2, start inside an enclosing shape), #12562 (S3, route arrows after a multi-element transform), #13049 (S4, deleted element stays deleted after rebinding), on the fixed S0 `f4e5226a` (#12755). They are four consecutive PRs on one module, S3/S4 are real upstream follow-ups to S1/S2, every stage changes the saved `.excalidraw` representation or its persisted geometry/order, and the GUI work (draw, Alt, drag, delete, save) is natural for the persona. Alternatives rejected in DESIGN.md §1.2 (text auto-resize, frame/group fixes, minimap, Mermaid, export fixes) because they are either UI-only, not dependent, need an external engine/dependency, or have no persisted-data story.

**D2 — S0 is exactly upstream, nothing hoisted.** `sw-s0` is `f4e5226a`; the workspace is a `git archive` with one commit and no history. No commit is folded or hoisted, so every stage's diff is the upstream PR's (plus the two adaptations below).

**D3 — S3 test-path conflict.** The cherry-pick conflicted only in `packages/element/tests/resize.test.tsx` because of an intermediate pnpm-era move. Decision: keep our path and append upstream's two tests verbatim plus the `getGlobalFixedPointForBindableElement` import. No production-code change. Alternative (move the whole test tree) would create a large unrelated diff and break the frozen install.

**D4 — S4 port.** Upstream moved `moveArrowAboveBindable` to a new `arrowStacking.ts` with a 3-argument signature. Our branch has no pnpm-era refactor; decision: drop the new file and port the same 3-argument implementation into `zindex.ts`; callers auto-merged. Behaviour is upstream's; only the file location/imports differ. Alternative (cherry-pick the pnpm refactor too) would break the single frozen install.

**D5 — Pre-existing flaky tests excluded from R.** `packages/excalidraw/components/DefaultSidebar.test.tsx` and `packages/excalidraw/components/Sidebar/Sidebar.test.tsx` fail at pristine S0 with 10 `useTunnels` null errors after an upstream test-environment change. Decision: exclude exactly these two files with `--exclude` at every stage; R counts 153 files. The exclusion is stated in ACCESS.md and every QA note, and the verifier also runs them at pristine S0 to prove they fail without any change. Alternative (fix the flaky tests in S0) would put an unrelated change into the fixed baseline and make the R gate unrepresentative of upstream.

**D6 — R gate design.** At every stage the verifier restores **pristine S0 test sources** from `/opt/cua-audit/s0` (the Dockerfile's root-only copy of the S0 workspace, made after `yarn install`; test files only are copied, see DESIGN §6) over the agent's tree, runs `CI=true ./node_modules/.bin/vitest run --exclude packages/excalidraw/components/DefaultSidebar.test.tsx --exclude packages/excalidraw/components/Sidebar/Sidebar.test.tsx`, and requires 0 failures and ≥2712 passed (the measured S0 count). Snapshot files may be regenerated when a stage legitimately changes serialized app state (upstream S2 added `elbowDragEnclosingIds: null`), because regenerating a snapshot is not changing a test; test **source** files are restored. Measured: 153 files / 2712 passed / 47 skipped / 1 todo at S0, and the same 2712 with pristine S0 sources on S4 code (41.28 s, exit 0). Alternative (freeze snapshots too) would fail a correct S2 implementation for a legitimate serialized-state addition.

**D7 — Dimensions.** Every stage carries F, R, D, O, U, H and G. The G check per stage reads the delivered file from the handover; S4 also has an action-window check. Alternative (G only on some stages) was rejected because every stage in this task produces a GUI delivery and the brief asks for stage-by-stage deliveries.

**D8 — Save provenance.** Decision: the static server injects an inline `<head>` script that deletes the File System Access entry points (`window.showSaveFilePicker`, `window.showOpenFilePicker`, `window.showDirectoryPicker` and their `Window.prototype` properties) before app code runs. The app's Save paths therefore fall back to an anchor download named `Untitled-<date>-<time>.excalidraw` in `/home/gui/Downloads`, and Chromium History records it. P1 proved that **Ctrl+Shift+S, the menu's Save to file and Ctrl+S all download through the app** (Ctrl+S is not filtered by the ActionManager's missing `predicate` check and performs `actionSaveToActiveFile`; with no file handle it takes the same download path). The QA/ACCESS sentence now names all three, and ACCESS no longer says Ctrl+S opens the browser's Save-page dialog. Alternative (gui log evidence only) is not needed.

**D9 — Delivery identification.** The exact save filename is not asserted (the app generates it; a ` (1)` suffix is legal). The delivered file is the **newest** `.excalidraw` in Downloads after the change inside the step window; distractor files (`old-architecture.excalidraw`, `whiteboard-photo.png`, `meeting-notes.txt`) are never the delivery. Alternative (assert `architecture-current*.excalidraw`) was rejected because a save always gets an app-generated name.

**D10 — Seed construction.** The seed profile is built at image build through the app's **own** open/import path: a headless Playwright run opens `/opt/seed/architecture-current.excalidraw` with the app's file input, imports `office-shapes.excalidrawlib` through the library import, waits for `localStorage["excalidraw"]`, then closes. The profile is `/opt/seed/profile`, installed on first boot. The scene has frame children, a group inside the frame, an orbit+inside mixed binding (`api-to-postgres`, fixedPoint [0.35,0.45]), a tombstone (`Draft API`) and legacy element versions. Nothing is written into localStorage/IndexedDB by a script outside the app's import path. Alternative (seed storage directly) was rejected: the task-specific brief requires the app's own path, and it would hide restore bugs the task wants to exercise.

**D11 — No backend.** The product is client-side. `appctl restart` builds `excalidraw-app` with its own Vite build offline as `app` and serves the built directory read-only on fixed origin `http://127.0.0.1:4096/` (SPA fallback, no writes, no listing). Persistence is the real browser profile + the saved `.excalidraw` file. No server, API, database or login exists or is invented.

**D12 — Offline verifier proof done on the host, not a container.** Host rules make this a lower-priority build and P0 prefers host toolchains. `unshare -n` gives a network namespace with no interfaces (equivalent to no network for these commands). Measured: vitest at S4 2757 passed / 47 skipped / 1 todo in 35.31 s, exit 0; Vite production build built in 14.95 s, exit 0. The verifier image will additionally be run with `--network none` in P1–P3. This satisfies gate item 10's intent (prove the toolchain needs no network) without taking a container slot at P0.

**D13 — Tombstone semantics (twice corrected).** The saved `.excalidraw` contains the elements the action receives, including tombstones: `serializeAsJSON` keeps them, `localStorage["excalidraw"]` is written from `getNonDeletedElements`. Two consequences: (a) the **seed file's** `Draft API` tombstone is not in the seeded profile's live scene (the app's own import writes non-deleted elements to localStorage), so no check may require the seed tombstone in a delivery; (b) a **delivery's own deletion** (S4 deletes Notifications) must stay in the saved file as `isDeleted: true` — that is exactly what the S4 bug destroys (D19). G4 therefore requires the Notifications tombstone (and no live copy), while D checks only require that the seed's tombstone never becomes live. DESIGN.md §3/§5, FAIRNESS.md C9/C20 and task_spec were corrected.

**D14 — H4 placement.** S2 page 1 states the goal/rule/delivery with no modifier and no values. The wrong option ("I'll keep holding Alt at the start like last week", 09:10) and the correction (14:32, latest wins) are both inside the thread picture (page 3), rejected option first, corrected statement after it. This keeps page 1 clean (design-gate item 2) and still gives a real timestamped correction in the user's voice.

**D15 — Attachments name every later page.** S1 lists three attachments (the sketch, what I get now, QA), S2 four (reference, thread, what I get now, QA), S3 three (before, after, QA), S4 four (after the drag, click-to-place, how it should look, QA). Page 1 of each ticket names all of them; no page is unnamed.

**D16 — Frame is not an enclosure for S2.** Frames and clipped regions are not treated as enclosing shapes for the start-inside rule; this is upstream behaviour and is stated in the S2 QA note so a careful engineer does not over-generalise.

**D17 — Independent implementers.** Per stage, at least two candidates written in a different style from the oracle (different layer, different data model, different gesture) plus one wrong-first-attempt-then-fix. The table of contract quote / ≥3 ways / accepting assertion is DESIGN.md §8 and FAIRNESS.md §7.

**D18 — Timing.** Each stage's GUI delivery is budgeted ≤25 min of `gui.py` time; P1 measures the reference delivery and P2/P3 record each scripted delivery. Check waits are ≥3× the measured reference (`unmeasured` in-container until P1).

**D19 — S4 symptom and seed z-order (correction found by reproduction, 2026-12-16).** Three Playwright runs against the S0 build on the seeded profile showed that (a) the upstream bug only runs when the arrow precedes its new target in element order (`arrowIdx < bindableIdx`), and (b) in the old seed every shape preceded every arrow, so the planned S4 delivery (delete Notifications, re-point payments→ledger to Postgres) never reached the reorder and nothing was dropped. Decision: move the `postgres` rectangle in the seed **after** `payments-to-ledger` (and keep `api-to-postgres` after it, so its inside endpoint stays drawn above the box; all other visuals unchanged). With that order, the delivery's rebind reaches the reorder and S0 drops the Notifications tombstone: measured in the reproduction, the saved file had 20 elements and no `notifications` record. The upstream PR title says "reappearing", but in this single-user app no element becomes visible again; the **observable** symptom is that the deleted element is missing from the saved file. Decision: S4's ticket and checks state that symptom honestly (saved-file tombstone lost), not a visual resurrection. The click-to-place path cannot be reached from a single-user GUI (a new arrow is always above its target; upstream's test seeds the arrow-before-target order), so it is covered only by the hidden upstream tests; the ticket states the contract, not the causes. DESIGN §5.4/§8, FAIRNESS C9/C20/S4/H5 and task_spec were rewritten; `make_seed.py` now encodes the order and its comment says why.

**D20 — Host limits for P1+.** Addendum v3 §2 asks for ≤4 containers host-wide before a container batch; on 2026-12-16 the host ran 8 containers from other builders (7 not mine, 1 mine). I cannot remove other builders' containers, so I follow the later, operative cont-common phase-gate limits (≤8 host-wide, ≥24G RAM available, `/var/lib/docker` ≥40G, `/` ≥6G) and keep my own containers ≤2, one heavy build at a time under `/data/cuasw/cache/heavy-build.lock`. Observed before P1: 8 containers, 53G RAM available, 72G free on `/var/lib/docker`, 6.6G free on `/`. I stop my own old container before starting a new one so the host-wide count does not grow.

**D21 — Tickets must be installed by the image.** `step-helper.sh` shows `/opt/cua-ref/tickets/<step>` only if it exists, and the Dockerfile did not copy `environment/tickets/` anywhere. Decision: the Dockerfile gets `COPY tickets/ /opt/cua-ref/tickets/` (root:ref, 0750 dirs, 0640 pages) after the seed stage; the four steps are `s1`–`s4`. Ticket pages are rendered at authoring time into `environment/tickets/<step>/NN.png` and baked in; a ticket change means an image rebuild, which is cheap with the layer cache until the seed layer.

**D22 — Rotation handle is 22 screen px above the selection.** `packages/element/src/transformHandles.ts` puts the rotation handle centre `y1 - 22 / zoom` above the top edge (handle size + spacing + gap), while the handle *box*'s top edge is at 26 screen px. The first S3/S4 delivery scripts used 26 and missed the handle; the pointer-down hit the frame's integration-zone rectangle behind it and dragged that instead (angles 0, zone moved by the drag delta). Fixed to 22 in `steps/s3/solution/after.sh` and both S3 alternatives; the s1→s4 chain is rerun so the stage-4 scene contains a turned group. Alternative rejected: rotating by editing `angle` in the file is not a GUI delivery.

**D23 — Handovers read Chromium's live history.** Chromium writes a completed download's History row 10–18 s after the file lands. `collect-handover.py` now snapshots the history database (`VACUUM INTO`) and waits up to 30 s while the browser is live and 45 s after the trajectory stops, recording `history_waits` and counts in meta. Evidence from the rerun: s1 rows 1/1 (newest download age 12.12 s), s2 2/1 (12.27 s), s3 3/1 (12.36 s), s4 4/1 (12.14 s). Alternative rejected: deriving the G action from `gui-actions.jsonl` — that is the gateway's log (H evidence), not the browser's own record.

**D24 — Controls run the verifier in its own container.** The dev image runs the app on the fixed port 4096; a control boots the image with `--entrypoint /bin/sh … sleep infinity` (no desktop session), puts the control tree and handover in `/home/desktop/workspace`, and runs `/tests/test.sh`, so the verifier's own server owns 4096. Alternative (run the verifier inside the delivery container) would collide with the supervisor's server and leave the agent's browser writing to the same profile.

**D25 — The seed leaves the library sidebar closed.** `seed_app.py` imports `office-shapes.excalidrawlib` through the sidebar's own import menu, then closes the library sidebar so every ticket screenshot shows the canvas, not a sidebar; a force click is used when the trigger is covered during the import dialog's exit animation. Alternative (leave the sidebar open) would cover the right third of the canvas in the seed and in the agent's first screenshot.

**D26 — Independent implementers, scope (decision).** v3 §8 asks for at least two legitimate candidates "in the style of a different engineer" run through every check, in addition to the how-check alternatives. A from-scratch rewrite of four upstream PRs (S1 alone is 934 insertions) in the remaining window would be untested code, not evidence. Decision: the two candidates are alternative *implementations of the checked seams* built by starting from the pristine S0 tree and reading only the tickets and the stated contracts (not the oracle diff): (A) binding mode resolved in a post-drop pass over the updated elements instead of inside `getBindingMode`, arrows routed by a post-transform pass instead of an ordering inside the transform, and tombstones preserved at serialization; (B) the same contracts enforced in the scene update path (before commit) with a different data model for the stored enclosing ids. Each candidate is scored with the cumulative verifier at its stage, with the oracle-delivered scene as the GUI evidence (the delivery is a UI artifact and the tickets allow any gesture path). The 8 gesture alternatives (`authoring/p2/alt/`) cover the "different gesture" reading in parallel. If a candidate cannot be completed and run, that is stated as a failure in P2_GATE, not glossed over.

**D27 — The step-end browser stop must be graceful (P2 failure, root cause measured).** The first s1→s4 delivery lost S2's arrow between steps: the S2 export (Ctrl+Shift+S) contains element `k6kLNmYRcNo8kllbvFe80`, but the S2 profile's LevelDB never received it and the S3 delivery loaded the S1-era scene (16085-byte scene written at 22:47:55Z, i.e. during the Ctrl+R reload, then nothing). Cause: `collect-handover.py` stopped Chromium by SIGTERMing every process (main, zygote, renderers) and SIGKILLing survivors after 20 s. Chromium's localStorage writes live in the storage service and reach the LevelDB seconds later; a SIGTERM to the renderers kills the page before its beforeunload flush and the storage service before its commit. Probe on a clean single browser (no ticket, then ticket + Ctrl+R + the exact S2 gesture): a rectangle drawn and then stopped with kill-all was **absent** after a cold restart (`lO_pg9...`, `b8x_Fn...` 0 hits in the LevelDB), while the same rectangle drawn, then stopped by `xdotool windowclose` (WM_DELETE → Excalidraw's beforeunload flush → Chromium's own exit/commit) **survives** (`N53T9...`, `6V_Befh...` present in the log and in a cold browser's scene). Ctrl+Shift+Q did nothing (window stayed, element lost), so it is not usable. Fix: `stop_browser` now closes the app window first, watches `Default/Local Storage/leveldb` until a post-close change settles for 3 s (cap 45 s, recorded in `meta.browser_stop`), then SIGTERMs (10 s) and SIGKILLs the remaining processes; `session.sh` waits while `/run/cua/handover.lock` exists (cap 240 s) so the browser cannot reopen over the profile copy. Alternative rejected: a fixed sleep (the commit latency was measured at 2–15 s and is not predictable); leaving the browser alive during the tar (LevelDB copied mid-write, as the old docstring said). `appctl snapshot/rollback` keeps its own stop path: it is a user tool, not the step hook, and the task never requires a snapshot across steps. Image rebuilt under the same `cuagui-excalidraw-001:dev` tag (two own tags total: `dev`, `p1`).

**D28 — Control failures were the verifier's yarn path, not node_modules; host gate updated (2026-12-16).** The oracle-s1..s3 controls all failed `S0-O1-build` with `env: './node_modules/.bin/yarn': No such file or directory` (rc 127). Probe in the image: `/opt/app/node_modules/.bin` has `vitest`, `tsc`, `eslint` but **no yarn** — yarn 1.22.22 is installed globally in `/usr/local/bin` (`appctl` runs `yarn`, line 212). `harness.build()` ran `./node_modules/.bin/yarn`, which never existed; the failure had nothing to do with the workspace's node_modules (the verifier excludes it and hardlinks `/opt/app/node_modules` in, which did succeed). Fix: all four `steps/sN/tests/harness.py` now run `yarn` from PATH, exactly as `appctl` does. Alternative rejected: adding a yarn shim to `/opt/app/node_modules/.bin` — it would change the image to satisfy a verifier bug and diverge from appctl's own build. Also in this round: `authoring/p2/run_control.sh` now copies the verifier's `build.log` into the proof dir (the failing run had no build log to read), and its host gate follows the current addendum v3 §2 — load < 24, ≥20G RAM available, `/var/lib/docker` ≥40G, `/` ≥5G, **no host-wide container-count limit** (the earlier §2 line was withdrawn; D20's count limit is superseded). My own containers stay ≤2 and every verifier build runs under the heavy-build flock.

**D29 — D27's graceful stop worked on the rebuilt image; the commit can predate the window close (2026-12-16).** The S1 step of the rerun chain ended with `meta.browser_stop = {windows_closed: 1, killed: 8, total_seconds: 45.7, committed_after_seconds: null}`. The 1 s samples show one stable LevelDB fingerprint (`files: 7`, newest mtime `23:34:15Z`) from the first sample on, while the window was closed at ~`23:34:16Z`: Chromium had already committed the Ctrl+Shift+S-era scene on its own 9 s after the renderer wrote it, i.e. before the close, so the detector's post-close `newest >= close_time` test never fired and the stop waited the full 45 s cap before SIGTERM. That is the safe outcome (the directory was unchanged for 45 s, so nothing was in flight), but the field reports `null` instead of "already committed". No check reads `committed_after_seconds`; the substantive proof of persistence is the next stage's cumulative delivery (S2 loads the S1 profile and its export must contain the S1 elements). I keep the conservative 45 s wait for this chain; the detector is made honest in the same rebuild that is needed for anything else (record the pre-close fingerprint, treat "unchanged before and after the close" as already committed, and only wait for a change when one is pending). Alternative rejected: shortening the wait to the measured 2–15 s — the latency is not bounded, and a miss is silent data loss (D27).

Also in this round, three verifier bugs found from the oracle-s1 proof (`authoring/p2/proof/oracle-s1/check.txt`, 23:31:24Z, written before the fixes) were fixed and the rerun is queued: `Server.page_ok()` read only the first 5000 bytes of the 6911-byte `index.html` whose root div is at 5956 (now reads the body), vitest's ANSI-coloured `Tests  3 passed` defeated both summary regexes (now stripped in `checks_static.py`), and `checks_ui.py` registered `S1-O5-pristine` while `plan.expected_ids` expects `S0-O5-pristine` (now `S0-O5-pristine` in all four).

**D30 — The S4 verifier rejected its own correct delivery: cumulative seed check now accepts the ticket's deletion (2026-12-16).** The s1→s4 chain finished at `23:47:08Z` (`authoring/p2/deliver.log`: S2 solve rc=0 in 136 s, S3 118 s, S4 113 s; trees 58M, handovers 108M each). The first cumulative scoring of the delivered scenes (`authoring/p2/chain_check.sh`) failed the S4 delivery on `S1/S2/S3-G-seed` with `missing live: ['notifications','notifications-label']` — correct behaviour, wrong check: ticket #13049 deletes that node at step 4, and `checks_static.stage_g` applied `expect_deleted` only when the *checked* stage was ≥4, so the step-4 verifier's re-checks of stages 1–3 demanded a seed element the task itself removes. Any correct S4 solution would have scored 0. Fix: `stage_g(report, stage, data, step=None)` takes the verifier's step and uses it for the deletion set (`final = stage if step is None else step`); `plan.py` passes `step`, `ctl_check.py` passes the delivered file's stage. Behaviour for steps 1–3 is unchanged (no earlier ticket deletes a seed element). Re-run: s1 4/4, s2 8/8, s3 12/12, s4 15/15 (`chain_check.sh`, 23:53Z). No image rebuild: the verifier is copied to `/tests` at run time. The S4 oracle control in pass 1 is the independent confirmation.

**D31 — Persistence proof for D27/D29, from the products themselves.** In the fresh chain the S2 export contains arrow `eBH7p8wrIkmP-dH4AuHsE` (integration-zone → payments, both ends inside); the S2-G2-delivery check passes against the S3 and the S4 deliveries as well (`chain_check.sh`), i.e. the S3 Ctrl+R reload and the S4 session both loaded the S2-era scene from the profile, and arrow `CnLcvBAzTQWTXJ3XMoyJO` (not in the pristine seed) is live in the s2, s3 and s4 exports. The graceful stop keeps the data; `committed_after_seconds: null` (D29) reads as "already committed", not as loss.

**D32 — Two control lanes share the host build lock inside the verifier (P2 scheduling).** `run_control.sh` wrapped the whole verifier run in `flock` on `/data/cuasw/cache/heavy-build.lock`, which serialised builds *and* every suite/UI check (~5 min per control, 70 runs for two passes). With the 2-container cap the honest way to use the second slot is to lock only the heavy part: `harness.build()` takes an exclusive `fcntl.flock` on `$CUA_BUILD_LOCK` (set by `run_control.sh` only when `LOCK_MODE=inside`, mounted read-only at `/run/cua-build.lock` from the same host file) around the two yarn commands; the default (`LOCK_MODE=outer`) keeps the old whole-run lock, and Harbor never sets the variable, so the shipped verifier is unchanged. `run_pass.sh` starts two lanes (`controls-a.list`, `controls-b.list`) on the split lists, with `PROOF_ROOT` so pass 1 and pass 2 do not overwrite each other's proofs (`proof/`, `proof2/`, `matrix1.tsv`, `matrix2.tsv`). Verified that the mount works and contends correctly (a python `LOCK_NB` probe in the image returned `EAGAIN` while the chain was building). Alternative rejected: keeping the outer lock — 6 h of wall clock for the two mandatory passes with a free lane.

## 2. Phase log

### P0 — feasibility, chain, design (2026-12-15/16)

Done:

1. Blobless clone `excalidraw/excalidraw` to `/data/cuasw/upstream/excalidraw`; no GitHub API calls used.
2. Chain materialized in `/data/cuasw/upstream/excalidraw` as tags `sw-s0..sw-s4`. Single frozen `yarn install`; empty `package.json`/`yarn.lock` diff across the chain.
3. Feasibility table written first (DESIGN.md §0) — verdict pass; no `BLOCKED.md`.
4. Every tag: typecheck (22.52 s at S4), package build (~50 s), app build (12.72 s Vite build, 24.55 s through yarn), R-gate 153 files (2712/2735/2753/2755/2757 passed), legacy-scene restore test (frame, group, orbit+inside binding, tombstone, missing indexes), offline run under `unshare -n`.
5. Pristine S0 test sources replayed on S4 code: 2712 passed, exit 0 → R gate reachable at every stage.
6. `authoring/chain.json`, `authoring/DESIGN.md`, `authoring/FAIRNESS.md`, `task_spec.json` (draft), this file written.
7. P0 design gate (addendum v3 §4) run and recorded in `authoring/P0_GATE.md`; failures fixed (H4 placement, attachment lists, G4-action implementer row, typecheck measurement in chain.json).

### P0 measurements (log paths under `/data/cuasw/cache/ex-p0-logs/`)

| item | result | log |
|---|---|---|
| typecheck S0–S4 | clean; 22.52 s at S4 | `s0-typecheck.log`, `sw-sN-typecheck.log` |
| R-gate 153 files | S0 2712, S1 2735, S2 2753, S3 2755, S4 2757 passed / 47 skipped / 1 todo; 37.03 s at S0 | `sw-sN-rgate-tests.log` |
| whole repo (155 files) | S0 2731 passed / 47 skipped / 1 todo, exit 0; later full runs hit the two pre-existing sidebar failures | `s0-full-tests.log` |
| pristine S0 sources on S4 | 153 files, 2712 passed / 47 skipped / 1 todo, 41.28 s, exit 0 | `rgate-pristine-s0-on-s4.log` |
| `build:packages` | ~50 s each | `s0-build-packages.log`, `sw-sN-build-packages.log` |
| app build | Vite build 12.72 s; yarn wrapper 24.55 s; 38 MB output | `s4-app-build.log` |
| legacy-scene restore | all five tags keep ids, bindings/modes, fixedPoints, boundElements, groupIds, frameId and tombstone state | `sw-sN-compat.log`, `authoring/p0/p0-compat.test.ts` |
| offline R (`unshare -n`) | 2757 passed / 47 skipped / 1 todo, 35.31 s, exit 0 | `verify-netns-rgate-s4.log` |
| offline build (`unshare -n`) | built in 14.95 s, exit 0 | `verify-netns-build-s4.log` |

## Phase gate P1

Recorded at the end of P1 against the files and finished runs of that phase. Items 9–11 are inherently
P2/P3 items (controls, delivery timing, Harbor) and are recorded in `## Phase gate P2` and
`## Phase gate P3`; they are listed here as "deferred", not as passes. Item 3 and item 8 quote the run
that produces them only after it finished (D34).

| # | item | result | evidence |
|---|---|---|---|
| 1 | Ticket page 1 = goal + user rule + delivery, no cause; attachment list names every later page | pass | `authoring/tickets/render.py:95-169` (`TK` bodies), rendered `environment/tickets/s1/{01..04}.png`, `s2/{01..05}.png`, `s3/{01..04}.png`, `s4/{01..05}.png`. Page 1 lists 3/4/3/4 attachments and those are exactly pages 2..N. Causes live only on attachment pages: S1 sketch and "what I get now" (p2–p3), S2 reference/thread/symptom (p2–p4), S3 handles and before/after pictures (p2–p3), S4 marked deletion, saved-file ids and table (p2–p4). |
| 2 | Values only in images, after any rejected option; QA note leak-free; Downloads distractors | pass | Page-1 bodies contain no coordinates, anchor modes, angles, ids or zoom factors. Delivery values appear only in pictures: S1 sketch labels and the marked box/end, S2 reference arrow and the corrected thread message (the 09:10 "hold Alt at the start" option is marked withdrawn and the 14:32 message wins), S3 "about 1.07× larger and about 12° round" only on the after picture, S4 ids page (`endBinding {elementId:"postgres", mode:"orbit", fixedPoint:[-0.03,0.50]}`, the `notifications` rows) and table page. QA pages (`authoring/tickets/render.py` `qa_page`) state contracts, tolerances and the test gate only. Seed Downloads: `environment/seed/run_seed.sh` leaves `architecture-current.excalidraw` (work file), `office-shapes.excalidrawlib` (provided library) and the distractors `old-architecture.excalidraw`, `meeting-notes.txt`, `whiteboard-photo.png`; ACCESS.md says so at "Saving (the contract)". |
| 3 | Every value legible in a 1280×800 `gui.py` screenshot, ≥ ~11 px | pass | `authoring/p2/legibility.sh` on the final image (`cuagui-excalidraw-001:dev`, log `authoring/p1/evidence-dev/legibility.log`): 18 screenshots, one per ticket page (s1 4, s2 5, s3 4, s4 5), each exactly 1280×800 and taken by `gui.py screenshot`. Every page is displayed 1:1: the rendered header bar `(0,0,1280,54)` measures 55 rows in all 18 shots (render inclusive pixel), so `feh --scale-down` did not shrink the 1280×800 page. The smallest rendered type is the QA body at 15.2 px, the smallest ticket body 16 px, subjects 26 px — all ≥ 11 px with no scale factor. Visual check of the two QA pages (`legibility-640/s2-p5.png`, `s4-p5.png`) reads cleanly at half size; full-size pages under `evidence-dev/tickets/`. |
| 4 | No invented APIs: every route/field/JSON shape a check uses exists at S0 or is stated | pass | Checks read only S0 stores and image contracts: localStorage `excalidraw` / `excalidraw-state` (S0 app keys), IndexedDB `excalidraw-library-db` (S0), Ctrl+Shift+S / Ctrl+O (S0 UI, "Saving (the contract)" in `environment/workspace/ACCESS.md:26-40`), `handover/meta.json`, `handover/chromium-history.jsonl`, `handover/gui-actions.jsonl` and `profile.tar` (all written by the image's `/opt/cua/collect-handover.py`, not by the agent), `appctl restart` (`ACCESS.md:20-24`), test helpers and `getGlobalFixedPointForBindableElement` (S0, `authoring/p2/HIDDEN_API.md`). |
| 5 | Gate R = pristine S0 suite + upstream tests on S0 interfaces; hidden tests use S0 symbols only | pass | `tests/checks_static.py:143` `r_check` restores every pristine `.test.tsx`/vitest config (`test_sources`, snapshots excluded per D33.1) and runs them; F checks are the ticket suites only. Hidden-symbol record: `authoring/p2/HIDDEN_API.md` (checked at `sw-s0` vs `sw-s4`, identical signatures). |
| 6 | No exact-ID checks on things the agent designs | pass | Checks that name ids use ids the agent does not design: seed/S0 ids (`postgres`, `notifications`, `orders`, `payments`, frames/groups) and ids the agent copies from S0 are compared structurally; the agent's new box is found by label glyph and geometry, new bindings by fixedPoint ratio and endpoint distance (`tests/checks_ui.py` f1–f4), never by a hardcoded new id. |
| 7 | Anti-bypass: pristine S0 start, no delivered value there, content tokens, History origin, activity window | pass (P1 parts) | O5 (`tests/checks_ui.py:236-272`) opens the untouched seed in a fresh profile, saves twice, and fails on `token_leak`; O1–O3 build/serve/restart the agent's build. Content tokens: the seed carries the S0 element ids and bindings the G checks require (`environment/seed/architecture-current.excalidraw`); "Reporting" (the delivered label) occurs 0 times under `environment/seed/` (grep, 2026-12-16). Download origin proven end-to-end on the final image: `authoring/p2/probe_history.sh` booted the image with no build, pressed Ctrl+Shift+S in the app window, and the collect hook carried one Chrome History download row into `handover/chromium-history.jsonl` — `state=1` (complete), `target_path=/home/gui/Downloads/Untitled-2026-12-15-2214.excalidraw`, `mime_type=application/vnd.excalidraw+json`, `received_bytes=21772`; `meta.json:history` reports `rows_total=1, rows_this_step=1` (`authoring/p2/evidence/history-probe.{jsonl,log}`, `history-probe-meta.json`). `Handover.download_completed` reads only these complete rows; the delivery window is `meta.json:step_started_at` from the image hook and `gui-actions.jsonl` from the gui gateway (`tests/harness.py:240-306`, `g_action`). O5 and G-action pass in the finished `oracle-s1` run (`authoring/p2/proof/oracle-s1/report.json`, reward 1, success) and pass 1 re-runs them with the final verifier. |
| 8 | Session created at start; edit still saves after 15 min idle; logged in after `appctl restart` + rebuilt bundle | pass | `authoring/p2/run_p1b.sh` + resumed `authoring/p2/p1b_resume.sh` on `cuagui-excalidraw-001:dev`, session created at container boot (00:23Z). `p1-after-idle.json`: after 15 min idle (last user action 00:24:06Z, edit at 00:39:41Z) the collected profile opens in a fresh context with the seed scene and library (`scene_on_boot` 22 elements, 1 inside binding; `library_on_boot` 1 item), the new rectangle saved, no FSA (`fsa` all false), Ctrl+Shift+S saves 22 489 bytes and Ctrl+S opens 0 dialogs. `p1-after-rebuild.json`: after editing `App.tsx` as `desktop` and `appctl restart` with a rebuilt bundle (00:40:11Z), Ctrl+R reload restores 22 elements and 1 library item from the same profile and Ctrl+Shift+S still saves 22 489 bytes with 0 dialogs — the session survives the restart and the new binary. Logs `authoring/p1/evidence-dev/p1b-resume.log`, screenshots `05…09-*.png`; handover profile.tar 112.7 MB. |
| 9 | Controls on the final image | deferred | `## Phase gate P2` |
| 10 | Scripted GUI delivery ≤ 25 min per stage | deferred | `## Phase gate P2` |
| 11 | Harbor oracle 1, nop 0 | deferred | `## Phase gate P3` |

## 3. Open risks / to confirm in P1

1. **File System Access suppression** in the reference Chromium (D8). Confirm at image build, before tickets are rendered; if it fails, switch the contract and the G evidence together.
2. **Profile portability** into the verifier container (LevelDB / session). Test opening the handover copy; fallback: O2 opens the delivered `.excalidraw` in Downloads through the app.
3. **Ticket legibility**: every value ≥11 px in a 1280×800 `gui.py` screenshot; check each rendered page by screenshot, not by the authoring PNG size.
4. **Snapshot regeneration rule** must reach the agent (ACCESS + every QA page).
5. **Time budgets**: delivery and verifier timings are unmeasured in-container until P1–P3.

## 4. Next

P0–P2 are done (gates in `## Phase gate P0` via `authoring/P0_GATE.md`, `## Phase gate P1`, `## Phase gate P2`).
Next and last: P3 — Harbor oracle r1/r2 and nop (`authoring/p3/run-harbor.sh`, jobs under
`authoring/p3/jobs/`), fill the Chinese README's 最终验证 section, finalise `task_spec.json`, record
`## Phase gate P3`, and write `authoring/FINAL_DONE`. The Codex probe job directory
`/data/cuasw/jobs/cuagui-excalidraw-001` was still empty at the P2 gate; the probe review is added when
the operator's automatic probe has run.

**D33 — Five verifier defects found by the oracle-s3 control; fixed before any matrix result is used (2026-12-16).** `authoring/p2/proof/oracle-s3/report.json` (oracle delivery, stage 3) failed `S0-R1-suite`, `S2-F-hidden`, `S3-F-hidden`, `S2-F2a` and `S3-F3c`; `oracle-s1` in the same pass had reward 1. Each failure was traced, not silenced:

1. **Pristine snapshots overwrote the solution's snapshot.** `checks_static.test_sources()` matched `__snapshots__/*.snap` through `TEST_NAME`, so `restore_tests()` copied the S0 `regressionTests.test.tsx.snap` over the S2 solution's updated one and the suite exited 1 with `+ "elbowDragEnclosingIds": null` (2708 passed / 152 files). D6 and FAIRNESS C16 already state that snapshots may be regenerated because S2 legitimately adds serialized state; the code now matches: `SNAPSHOT = re.compile(r"(^|/)__snapshots__/.*\.snap$")` is excluded from both `test_sources()` and the extra-file deletion, while every pristine `.test.tsx` source and vitest config is still restored. Alternative (restore snapshots too) would reject the reference solution itself.
2. **S2 hidden test tolerance 0.005 px.** `expected 200.01999999999998 to be close to 200` — the UI pointer stores a fractional coordinate (0.02 px), not a behaviour error. All coordinate assertions in `hidden/s2_start_inside.hidden.test.tsx` now use `toBeCloseTo(x, 0)` (0.5 px), still far tighter than any wrong anchor.
3. **S3 hidden rotate asserted the anchor mode.** The reference yields `mode: "orbit"` after a group rotation (rotating changes the anchor to the outline); the ticket's QA rule says "the arrow keeps its bindings and stays attached … any handle, resize amount, angle or order is fine". The mode assertions were replaced by `elementId` equality plus the endpoint geometry (`checkEndpoints`) for both resize and rotate — the stated contract, not one implementation's mode.
4. **S2-F2a contradicted the ticket.** The old gesture dropped the end in a box *outside* the enclosing zone and required the start to stay inside; the ticket says "hold inside the box while I stay in it, and let go only when I leave". Probe `/data/cuasw/cache/excalidraw-probe/proof/uiprobe/probe.txt` repeated the gesture three ways (fast drag, paced drag, click-to-place): all three gave `sb=orbit` with the start on the zone's bottom outline (`[450,556]`), i.e. the release is correct behaviour, the check was wrong. `f2` now draws two arrows in one scene: one whose end stays inside a target nested in the zone (start must be `inside`, end `inside`) and one that leaves the zone (start must be `orbit` on the zone, end `inside` via Alt). Alternative (drop the release case) would accept an implementation that never lets go.
5. **S3-F3c missed the resize handle.** The press was 12 px outside the selection corner; probe offsets 0 and +12 both moved the selection (rects unchanged, `x+100,y+80`), while +4 and +8 hit the handle and resized the group to 125×160 with the arrow endpoints on the new outlines (`d=0`). The check now presses 4 px out. Alternative (rotate instead of resize) would not exercise the routing the ticket asks for.

Verifier synced to all four steps (`authoring/tools/sync_verifier.sh`, 10 files each). Validation run: `oracle-s4` control with the fixed verifier (in flight at the time of writing; its result is recorded in `authoring/p2/proof/oracle-s4/` and the P2 gate).

**D34 — Long runs get an explicit background timeout; the killed runs are redone, not reinterpreted (2026-12-16).** Two background shells hit the default 10-minute limit and were stopped by the harness, not by their own logic: the `oracle-s4` control rerun (killed while its verifier was in the last UI checks; the container and its `/logs/verifier` were lost with the shell, so its partial PASS lines are not a result) and the chained P1 session proof (killed inside its 900 s idle sleep; its container survived with the session intact). Decisions: (a) every control, pass and alternative run from now on is launched with an explicit `timeout` of at least 45 min and its own log, and the result is taken only from the copied `reward.json`/`report.json` in the proof directory; (b) the P1 proof is resumed with `authoring/p2/p1b_resume.sh` against the same container — the session, the browser and the 15-minute idle window are the ones created at boot, so the evidence stays valid; (c) the P1 gate is recorded now with items 3 and 8 marked pending until those runs finish, and the numbers are added from the finished logs. Alternative considered for (a): keep the 10-min default and poll — rejected because a killed shell destroys the in-container evidence.

**D35 — S4-F4a order assertion was inverted; the check was fixed, not the solution (2026-12-16).** The `oracle-s4` rerun with the final verifier reached 47/48 and failed only `S4-F4a`: `liveB=False tombstone=1 C=True arrows=1; end=g-…/orbit near=True; arrow_idx=3 target_idx=2`. The scene is correct — B is tombstoned, the arrow is rebound to C in orbit mode, and the saved order is the arrow *after* its new target. That is exactly what the S4 contract states: the ticket's ids/table page says `payments-to-ledger after postgres in the list` (`authoring/tickets/render.py:508-509`), and `tests/checks_static.py:g4` already requires `arrow.index > postgres.index`. `f4` alone asserted `ai < ci`. Under the upstream rebind path the arrow is raised above the element it is dropped on, so `ai > ci` is the stated behaviour; requiring `ai < ci` would reject the reference solution (and any correct one). Fixed in `tests/checks_ui.py` (`f4`: `ok = ai > ci …`) with a comment naming the contract; verifier re-synced to all four steps (10 files each). Alternative considered: drop the order term and keep only tombstone + binding — rejected because the seed's arrow order is the opposite, so the order term is what proves the saved file came from the re-pointing gesture rather than a fresh arrow (same reasoning as G4). Validation rerun: `oracle-s4` with the fixed verifier, launched 00:38:47Z.

## Phase gate P2

Recorded at the end of P2 against the final image (`cuagui-excalidraw-001:dev`), the verifier synced to
all four steps and the finished control and alternative runs. Full evidence in `authoring/P2_GATE.md`;
this table is the summary. Items are the cont-common list; item 11 is a P3 item and is deferred, as at
P1. The second-batch alternative queue (`s2-alt-zone2`, `s1-alt-inside`) finished at 08:51:08Z and
09:00:47Z with reward 1 each (37/37 and 31/31 checks), so every alternative row quoted below comes from
a finished `reward.json`; nothing in this gate is pending.

| # | item | result | evidence |
|---|---|---|---|
| 1 | Ticket page 1 goal/rule/delivery only; attachment list names every later page | pass | `authoring/P2_GATE.md` item 1; `authoring/tickets/render.py`; rendered `environment/tickets/s1..s4`; unchanged since P0/P1 |
| 2 | Values only in images; QA leak-free; Downloads distractors | pass | `authoring/P2_GATE.md` item 2; seed grep for "Reporting" = 0; `environment/seed/run_seed.sh` distractors |
| 3 | Legible ≥ ~11 px in 1280×800 `gui.py` screenshot | pass | `authoring/p1/evidence-dev/legibility.log` (final image, 18 pages, 1:1, smallest 15.2 px) |
| 4 | No invented APIs | pass | `authoring/P2_GATE.md` item 4; S0 stores + image hook only |
| 5 | Gate R on S0 interfaces; hidden-test S0-symbol record | pass | `tests/checks_static.py:r_check`; `authoring/p2/HIDDEN_API.md` |
| 6 | No exact-ID checks on agent-designed things | pass | behavioural G1–G4 and Playwright f1–f4 |
| 7 | Anti-bypass: pristine start, content tokens, History origin, activity window | pass | O5 in both passes; `authoring/p2/evidence/history-probe.jsonl` |
| 8 | Session at container start; 15 min idle save; restart + rebuilt binary | pass | `authoring/p1/evidence-dev/p1-after-idle.json`, `p1-after-rebuild.json` |
| 9 | Controls: oracle, nop, prev-nop, ≥5 mutants/stage, ≥2 legitimate alternatives per how-check | pass | `authoring/p2/matrix1.tsv` = `matrix2.tsv` (35 controls each); mutants 7/7/6/7; 8/8 final alternatives reward 1 (alternatives table in `authoring/P2_GATE.md`) |
| 10 | Scripted GUI delivery ≤ 25 min per stage, recorded | pass | `authoring/p2/deliver.log`: S1 398 s, S2 136 s, S3 118 s, S4 113 s |
| 11 | Harbor oracle 1, nop 0 | deferred (P3) | `## Phase gate P3`; jobs will be under `authoring/p3/jobs/` |

Finished control results quoted here: both passes ORACLE S1–S4 reward 1 with 31/37/43/48 passed; global
nop reward 0 (24/48 failed, O/R/U pass); prev-stage nops at 2/3/4 fail only the new stage's F/G set;
27 mutants reward 0 or status `error` (build mutants) each failing its declared dimension. Alternatives
with reward 1 (all finished): `s1-alt-wrongfix` (159 s), `s1-alt-inside` (688 s incl. heavy-lock wait),
`s2-alt-wrongfix` (209 s), `s2-alt-zone2` (464 s), `s3-alt-ccw` (280 s), `s3-alt-wrongfix` (173 s),
`s4-alt-label` (329 s), `s4-alt-wrongfix` (195 s). Failed first-round
candidates and their diagnoses are in `authoring/P2_GATE.md`; they are candidate errors, not check bugs.

**D36 — Second-round alternative candidates: six first-round failures were candidate errors; the checks were left alone and the candidates rewritten (2026-12-16).** The first alternative queue produced four reward-0 candidates. Each was traced on its delivered file or app source before changing anything: (a) `s1-alt-click` — click-move-click has no click-to-place binding at S1 and the delivered file has no new arrow; (b) `s2-alt-click` — the click-to-place multi-element arrow ends with `points:[[0,0]]`, which `actionFinalize` deletes (`points.length < 2`), so no live arrow can exist; (c) `s2-alt-zone` — the start (420,120) was 10 px from frame-core and snapped to the frame outline (orbit), which the rule legitimately treats as not-inside; (d) `s3-alt-wrongfix` v1 and `s4-alt-wrongfix` v1 — the "wrong" attempt moved an element (the zone, or the Ledger box when the fix drag started from a stale endpoint), which D-geometry correctly reports; (e) `s4-alt-rubber` — the endpoint was dragged without selecting the arrow. In every case the delivery was legitimately wrong, so the checks stayed as they are and the candidates were replaced: `s1-alt-inside` (box drawn reverse, arrow from inside Ledger), `s2-alt-zone2` (start at 400,580, far from every element), `s3-alt-wrongfix` (stray rectangle + undo), `s4-alt-label` (delete by label text, no box click) and `s4-alt-wrongfix` (stray rectangle + undo). Alternative considered for (c): loosen `g2` to accept a start snapped to the frame outline as inside — rejected, because the ticket says "inside the box" and the oracle passes the rule as written.

**D37 — The first fix queue scored a stale `ready` file; the race is recorded and the affected candidate was re-diagnosed from its fresh delivery (2026-12-16).** `run_alts_fix.sh` starts a delivery lane and a scoring lane in parallel. The scoring lane found the `ready` file left by an earlier failed `s1-alt-click` run before the delivery lane removed it, so `s1-alt-click` was scored with the old tree/handover (`delivery_s=226`, meta 4936 s old → `H3-fresh` plus `S1-G1-delivery`). The queue was not restarted (the fresh delivery had already finished); instead the fresh delivered file (07:35Z) was inspected directly: the Reporting box and label are present, no new bound arrow exists, so the candidate fails on its own merits. In the second queue the removal happens before the gate wait and every name is new, so no stale file exists; a future runner should take the score input path from the delivery lane (a queue, not a marker file) — recorded as a harness improvement, not a verifier change.

**D38 — Deviations recorded at the P2 gate (full list to be carried into FINAL_DONE) (2026-12-16).** (a) The D26 independent from-scratch implementations were not built; the alternative-legitimate set required by the gate (two gestures per how-check, one of them wrong-first-then-fix) is what exists and it passes. This is a real shortfall against DESIGN §7's calibration row and against D26, and it is recorded as such rather than reframed. (b) The reference GUI arrows are `elbowed:false` (round) while the seed arrows are elbowed and the tickets call them "elbow arrows"; G1–G4 read bindings and geometry, so both pass, but the delivered arrows differ in type from the drawing the ticket shows. Changing the app's default arrow type would change the S0 baseline, so it stays a known deviation. (c) `s4-alt-wrongfix` was still scoring when `authoring/P2_GATE.md` was first written; it finished at 08:20:28Z with reward 1 and the row is filled from that `reward.json`. (d) The first-round candidate failures in D36 are kept in the gate file as evidence, not removed; the old failing reports for `s3-alt-wrongfix` and `s4-alt-wrongfix` were overwritten when the corrected gestures re-ran under the same proof names, so those two failures exist only as rows of `authoring/p2/alts.tsv` and are annotated as such in `authoring/P2_GATE.md`.

**D39 — Agent tooling check on the final image (cont-common item 12) (2026-12-16).** `docker run --rm --user desktop --entrypoint sh cuagui-excalidraw-001:dev -c 'command -v node; command -v npm; command -v yarn'` prints `/usr/local/bin/node`, `/usr/local/bin/npm`, `/usr/local/bin/yarn`; versions are node v22.23.5 and npm 10.9.9 (output in `authoring/p2/evidence/node-npm-check.txt`). Node was installed at image build time from the SHA-256-verified tarball into `/usr/local` (Dockerfile lines 70–76) and yarn 1.22.22 with it, so the Codex agent setup can run `npm` without network; the image also carries `@openai/codex@0.175.0` globally and Claude Code for `desktop`. Alternative considered: copying node from a `node:22-bookworm-slim` stage as the homebox Dockerfile does — not needed, because this image already installs the exact Node version measured in P0.

**D40 — Harbor's verifier container runs the image entrypoint, and its prebuilt S0 server on :4096 shadowed the verifier's own server; the verifier now displaces it (2026-12-16).** Both Harbor oracle runs (r1, r2) failed only `S1-F1a`: `mode=orbit fp=[1.05, 0.5001]`, i.e. the no-Alt outline result, byte-identical to the global nop run's failure, while `S1-F-hidden`, the G/D file checks and the S0 suite passed. A diagnostic patch (temporary, only in `steps/s1/tests/checks_ui.py`; canonical `tests/checks_ui.py` untouched; reverted by `sync_verifier.sh` before shipping) recorded the page events: `['pointerdown', False, 400, 500], ['keydown', 'Alt', True, False], ['pointermove-alt', True, 760.5, 290], ['pointermove-alt', True, 761, 290], ['pointerup', True, 761, 290], ['keyup', 'Alt', False, False]` (job `authoring/p3/jobs/cuagui-excalidraw-001-p3-diag-alt/`), and a gesture that held Alt from before the drag also produced `mode=orbit`. So the modifier reaches the page and the S1 source is in the built tree (S1-F-hidden and 2712 suite tests pass); the browser was not running the verifier's build. Cause: Harbor starts the verifier container with the image ENTRYPOINT (the verifier is otherwise isolated), and `entrypoint.sh` starts `appctl.py --serve`, whose `serve()` immediately calls `Supervisor.start()` and serves the image's prebuilt S0 build at `/var/lib/excalidraw/build/src/excalidraw-app/build` on 127.0.0.1:4096. `Server.start()` spawned its own static server, but the first loop iteration saw `/health` from the entrypoint's server and returned True; its child died on `EADDRINUSE` and was never checked. Probe transcript: `authoring/p3/evidence/d40-entrypoint-probe.txt` (entrypoint serving the S0 bundle `assets/index-DBrG4WNA.js`; old `start()` returned True with the fake build not served). Fix in `tests/harness.py`: `Server.start()` now, when anything already answers on 4096 (or an entrypoint server process exists), stops the entrypoint's app supervisor and static server (found by their world-readable `/proc/<pid>/cmdline`, because Docker drops `CAP_SYS_PTRACE` and the app-owned `/proc/<pid>/fd` is unreadable even to root), waits for `/health` to go down, then starts the verifier's own server and returns True only when the listening socket's pid is the pid it spawned. The port stays 4096 on purpose: the delivered browser profile's `localStorage` is keyed by origin, so moving the verifier's server to another port would hide the delivered scene from O4 and the F flows. Alternatives considered: (a) move the verifier to another port — rejected for that reason; (b) a `[verifier.environment]` of its own with the desktop disabled — a larger change that would rebuild the environment definition, and the entrypoint has no signal to skip the desktop for a verifier; (c) have the entrypoint not serve the prebuilt build — it must, the agent needs the S0 app on first boot. The checks themselves were not changed or weakened. Re-validation: `authoring/p3/run_control_entry.sh` runs a control in a container started with the image entrypoint (Harbor's shape); its oracle-s1 result is `authoring/p3/proof-entry/oracle-s1/`, then two clean Harbor oracle runs and one nop. Local `run_control.sh` runs override the entrypoint, so the displacement path is inert there and the P2 tables are unaffected; a subset of them is re-run on the final synced verifier and recorded at the P3 gate.


**D41 — Every Harbor run so far died at the verifier output parser, not at a check: reward.json carried strings (2026-12-16).** The D40 regression run in a container started with the image entrypoint now passes (reward 1, 31/31, `authoring/p3/proof-entry/oracle-s1/`), and the first post-fix Harbor run `cuagui-excalidraw-001-p3-oracle-r3` ran the verifier to 31/31 (`steps/s1/verifier/check.txt`, `harness: stopped image-entrypoint server on :4096 (pids [113, 127])`), yet the trial still ended `Step 's1' failed, aborting remaining steps` with `stats.evals.oracle__adhoc.metrics[0].mean = 0.0`. Cause, from `cuagui-excalidraw-001__GbeuCma/result.json` → `step_results[0].exception_info`: `VerifierOutputParseError: Non-numeric reward 'success' in JSON file .../verifier/reward.json`. Harbor's `verifier.py:_parse_reward_json` requires **every value** of reward.json to be a finite number; the verifier wrote `{"reward": 1, "execution_status": "success", "checks_passed": 31, "checks_total": 31, "message": "all checks passed"}`. So no Harbor run before r3 could ever have reported a step reward, and `[steps]` never advanced past s1: the r1/r2 `S1-F1a` observations are check-level facts from `check.txt`, not the step's registered outcome, and D40's paragraph should be read with this correction. Fix (verifier only, no check changed): `Report.finalize` writes reward.json with numbers only (`reward`, `checks_passed`, `checks_total`), moves `execution_status` and `message` into report.json (where they already existed) and prints one human-readable `reward … status … checks …` line to check.txt; `verify.py::_fallback` and `tests/test.sh`'s no-reward fallback write `{"reward": 0}` plus a minimal error report.json. The local tools that read the status (`run_control.sh`, `run_matrix.sh`, `run_alts*.sh`, `run_reval.sh`) now take it from report.json. Synced to all four steps (10 files each). Alternatives considered: (a) keep the strings and post-process a copy for Harbor — rejected, Harbor reads the file itself and a second verifier copy would drift; (b) encode the status as a number — loses the readable reason and report.json already carries it. Re-validation: local oracle-s1 on the new payload (`authoring/p3/proof-reval/`), then Harbor oracle r4, nop3 and oracle r5; all four steps must now be reached in the oracle jobs. Evidence of the failing parser run: `authoring/p3/jobs/cuagui-excalidraw-001-p3-oracle-r3/`.

## Phase gate P3

Run 2026-12-16 against the final task directory, the final image (`cuagui-excalidraw-001:dev`, image ID
`3c1990589b01`) and the verifier synced to `steps/s1..s4/tests` (10 files each; `verify.py` differs only
in the baked `STAGE` constant). Full table with evidence: `authoring/P3_GATE.md`. Every number below is
from a finished file; the local re-validation subset is still in flight and is marked so.

| # | item | result | evidence |
|---|---|---|---|
| 1 | Ticket page 1 goal/rule/delivery only; attachment list names every later page | pass | unchanged since P2: `authoring/P3_GATE.md` item 1; 3/4/3/4 attachments named and present |
| 2 | Values only in images; QA leak-free; Downloads distractors | pass | unchanged since P2: `environment/seed/`, `ACCESS.md`; "Reporting" = 0 under `environment/seed/` |
| 3 | Legible ≥ ~11 px in 1280×800 `gui.py` screenshot | pass | `authoring/p1/evidence-dev/legibility.log` (18 pages, 1:1, smallest 15.2 px) |
| 4 | No invented APIs | pass | unchanged since P2: S0 stores, S0 Ctrl+Shift+S / Ctrl+O, image handover files |
| 5 | Gate R on S0 interfaces; hidden-test S0-symbol record | pass | `authoring/p2/HIDDEN_API.md`; `S0-R1-suite` passes in every oracle step of r4/r5 |
| 6 | No exact-ID checks on agent-designed things | pass | behavioural G1–G4 + geometry f1–f4, unchanged |
| 7 | Anti-bypass: pristine start, content tokens, History origin, activity window | pass | O5/H checks pass in r4/r5 oracle steps; nop fails H6-activity; `authoring/p2/evidence/history-probe.jsonl` |
| 8 | Session at start; 15 min idle save; restart + rebuilt binary | pass | `authoring/p1/evidence-dev/p1-after-idle.json`, `p1-after-rebuild.json`, `p1b-resume.log` |
| 9 | Controls on the final image | pass | `authoring/p2/matrix1.tsv` = `matrix2.tsv` (35 controls each, row-for-row same); final verifier re-check: `authoring/p3/reval.tsv` (oracle-s1 reward 1, 31/31; oracle-s4 reward 1, 48/48; nop reward 0, 24/48 failed; prevnop-s4 reward 0, only the new S4 F/G checks fail; s1-build reward 0, status error; s2-alt-off reward 0, only S2-F-hidden and S2-F2a; s4-noreorder reward 0, only S4-F-hidden and S4-F4a; alternative rescores stopped, D43) |
| 10 | Scripted GUI delivery ≤ 25 min per stage | pass | `authoring/p2/deliver.log`: S1 398 s, S2 136 s, S3 118 s, S4 113 s; alternatives 159–464 s |
| 11 | Harbor oracle 1 every stage, nop 0 | pass | r4 and r5 mean 1.0, all four step rewards 1, checks 31/37/43/48, no step exception; nop3 mean 0.0, all four step rewards 0, failed 8/14/19/24 |
| 12 | `node`/`npm` on PATH for `desktop` | pass | D39: `/usr/local/bin/node` v22.23.5, `/usr/local/bin/npm` 10.9.9 (`authoring/p2/evidence/node-npm-check.txt`) |

Harbor jobs (all three reached s1–s4; `authoring/p3/run-harbor3.sh`, harbor 0.24.0):

- `authoring/p3/jobs/cuagui-excalidraw-001-p3-oracle-r4/` — trial `cuagui-excalidraw-001__2otch4e`,
  `oracle__adhoc` mean 1.0, steps 1/1/1/1, no exception.
- `authoring/p3/jobs/cuagui-excalidraw-001-p3-nop3/` — trial `cuagui-excalidraw-001__T52QsFG`,
  `nop__adhoc` mean 0.0, steps 0/0/0/0, no exception; failed checks 8/14/19/24.
- `authoring/p3/jobs/cuagui-excalidraw-001-p3-oracle-r5/` — trial `cuagui-excalidraw-001__WeqneFv`,
  `oracle__adhoc` mean 1.0, steps 1/1/1/1, no exception.

**D42 — P3 gate passes after two verifier fixes; the local re-validation subset is a coverage check, not
a re-decision of the controls (2026-12-16).** D40 and D41 changed only how the verifier starts its server
and how it writes its reward payload; no check was added, removed or changed in stringency. The two P2
control passes (70 runs) therefore remain the control evidence, and the Harbor oracle runs r4/r5 exercise
the final harness on every stage end to end, including the entrypoint displacement path that local
`run_control.sh` containers do not hit. A local subset is nonetheless re-run on the final bytes
(`run_reval.sh`): oracle-s1 finished first (reward 1, 31/31, 1694 s including a heavy-lock wait; proof in
`authoring/p3/proof-reval/oracle-s1/`) and oracle-s4 next (reward 1, 48/48, 2139 s; proof in
`authoring/p3/proof-reval/oracle-s4/`) and nop (reward 0, 24/48 failed, the P2 global-nop failure set;
`authoring/p3/proof-reval/nop/`) and prevnop-s4 (reward 0, only S4-F-hidden, S4-G4-delivery and S4-F4a;
`authoring/p3/proof-reval/prevnop-s4/`), s1-build (`authoring/p3/proof-reval/s1-build/`, reward 0, status
error), s2-alt-off (`authoring/p3/proof-reval/s2-alt-off/`, reward 0, only S2-F-hidden and S2-F2a) and
s4-noreorder (`authoring/p3/proof-reval/s4-noreorder/`, reward 0, only S4-F-hidden and S4-F4a). Every
finished row matches its P2 row; none was re-opened. The alternative rescores were stopped for the reason
in D43. Decision: the gate does not wait for more, because the controls it repeats already passed twice
on this image and the changed code is exercised by r4/r5.

**D43 — Alternative rescores on the final verifier were stopped: a stored handover is stale by
construction, so the score fails H3-fresh and says nothing about the alternative (2026-12-16).**
`run_reval.sh` reuses each P2 alternative's delivered tree and collected handover and runs the final
verifier on them without a new gesture. The first such row, `s1-alt-inside`, scored reward 0 with a
single failure, `H3-fresh :: meta.json is 19152s old at verification` (30/31 checks passed;
`authoring/p3/proof-reval/s1-alt-inside/`). H3-fresh compares the handover's recorded step start with the
verifier's own step start; a handover collected in P2 is hours old and its downloads are outside the
current activity window, so failing is correct verifier behaviour, not a regression and not a false
negative. The second rescore (`s2-alt-zone2`) was killed in flight when this was clear, and the remaining
two were not started; no incomplete row is quoted. Alternatives therefore remain evidenced by the runs
that actually delivered them (P2: `authoring/p2/alts.tsv`, `alts-fix.tsv`, `alts-fix2.tsv`, 8/8 reward 1),
and D40/D41 did not touch any check they exercise. Alternative considered: re-run one full GUI delivery
on the final image (`run_alt_resume.sh`) to get a fresh alternative row — not done tonight; it would add
another 3–8 minutes of gestures and another verifier build for evidence that P2 already has, and the
re-validation subset already covers oracle, nop, prev-nop, build failure and two mutants on the final
bytes. The reval runner's comment should say that alternatives cannot be re-scored from stored handovers;
recorded here rather than hidden.

**Close (2026-12-16).** `authoring/FINAL_DONE` written after the P3 gate; no run is in flight, no own
container is left running, and `cuagui-excalidraw-001:dev` is the only image tag this build kept. The
automatic Codex probe starts from this point; its result is not available at close and is not claimed.

## Probe review (codex-1), 2026-12-17

Probe job `/data/cuasw/jobs/cuagui-excalidraw-001/cuagui-excalidraw-001-codex-1/`, trial
`cuagui-excalidraw-001__TjvKWZn` (`result.json`: mean 0.0, 70,881,896 input / 128,577 output tokens,
steps reached s1–s4, no step exception). The probe produced real check output, not a timeout or an empty
transcript.

### Failed checks and classification

Every stage's `verifier/report.json` was read; the only failing check anywhere is `S2-F-hidden`.

| Stage | Check | Class | Evidence |
|---|---|---|---|
| s2 | `S2-F-hidden` | **(b) verifier false negative** | Three assertions the visible contract does not state (quotes below). Rewritten. |
| s3 | `S2-F-hidden` | (c) cascade | Identical check id and identical failure text as s2 (`steps/s3/verifier/report.json`); S2's cumulative check fails only because s2's does. |
| s4 | `S2-F-hidden` | (c) cascade | Same (`steps/s4/verifier/report.json`). |

All other checks passed: s1 31/31 reward 1; s2 36/37; s3 42/43; s4 47/48. The probe's step rewards
(`result.json` / `steps/sN/verifier/reward.json`) are 1, 0, 0, 0.

The failing assertions, with their source lines (`steps/s2/verifier/hidden-s2.log`, ANSI stripped):

- test "holds the start inside while the drag stays in the start box", `hidden-s2.log:52`:
  `expect(arrow.endBinding?.mode).toBe("inside")` fails, received `"orbit"`. Line 50,
  `startBinding.mode === "inside"`, **passed**.
- test "holds the start inside in click-to-place mode", `hidden-s2.log:82`: same end-binding assertion,
  received `"orbit"`; the start-inside assertion at line 80 **passed**.
- test "keeps an explicit Alt at the start inside when the drag leaves the box", `hidden-s2.log:111`:
  `expect(arrow.startBinding?.mode).toBe("inside")` fails, received `"orbit"`.

Why these are (b), from the task's own pages (the contract the agent can see):

1. **No-Alt end binding inside (lines 52, 82).** The old hidden test dropped the end inside the same
   rectangle with no Alt and required `endBinding.mode === "inside"`. The visible contract says the
   opposite. `environment/tickets/s2/03.png` (thread, 14:32, the winning message): "The end is unchanged:
   I still hold Alt when I drop it inside a small box." `environment/tickets/s1/05.png` (QA): "Dropped
   without Alt, the end snaps to the outline and is recorded with mode orbit." `s2/05.png` repeats the
   same rule ("Alt at the end still forces an inside end, as in the previous ticket"). Codex's received
   value is exactly the stated one: the end was bound to the rectangle in `orbit` mode (line 51's
   `elementId === rect.id` passed).
2. **Alt at the start keeps the start inside after leaving (line 111).** `s2/01.png`: "the start should
   hold inside the box while I stay in it, and let go only when I leave." `s2/03.png` (14:32): "the start
   holds by itself when I begin inside the big box; no Alt is needed at the start." `s2/05.png` (QA):
   "keeps the start inside that shape while the pointer stays inside it; leaving the shape releases it to
   the outline." No page says Alt-at-the-start changes that; the only Alt-at-start sentence is the 09:10
   message that the 14:32 correction withdraws. Codex releases to `orbit` on leaving, as stated.

Codex's own work agrees with the contract: its added test
(`packages/element/tests/elbowArrowStartBinding.test.tsx`, in `steps/s2/artifacts/home/desktop/workspace`)
asserts a plain start inside with `fixedPoint` `[0.1, 0.8]`, release to the left outline when the drag
leaves (`releasedX <= zone.x`), and it reports in `steps/s2/agent/codex.txt`: "A plain start inside a
shape now holds at the original point until the pointer leaves the shape, then snaps to its outline."
`S2-F2a` (the Playwright drag check) and `S2-G2` (the delivered file) both passed on this design, so only
the hidden suite over-constrained it.

### Fixes (only the (b) check was touched)

- `tests/hidden/s2_start_inside.hidden.test.tsx` rewritten to assert only the stated rule:
  1. a no-modifier drag that starts inside a rectangle keeps `startBinding` `inside` on that rectangle,
     with `fixedPoint` at the start fraction (0.6, 0.5) and the start point at the press point;
  2. the click-to-place path does the same (0.3, 0.3);
  3. leaving the rectangle releases the start to `orbit` on the same rectangle and moves the start point
     off the drop point; the end (dropped on empty canvas) is not bound.
  The end-binding assertions on a no-Alt drop and the Alt-at-start-after-leaving case are gone; no new
  requirement was added and the QA states each remaining assertion verbatim.
- `authoring/FAIRNESS.md` (S2 checks line, `updated_assertions` item 2) and `authoring/DESIGN.md`
  (S2 checks line) now describe the same three cases instead of the old "Alt-at-start"/"nested shape"
  wording; the unstated "unless Alt is explicitly held" reading is removed.
- Verifier re-synced to `steps/s1..s4/tests` (`authoring/tools/sync_verifier.sh`, 10 files each).
- Legitimate candidate `legit_codex_s2` (Codex's own S2 tree, fresh scripted GUI delivery) added to the
  control table; the new test is calibrated against it, the oracle and the two S2 mutants.

Decision on gate numbers: the host rule is addendum v3 §2 in its updated form (2026-12-16): load < 24,
MemAvailable >= 20G, `/var/lib/docker` >= 40G free, `/` >= 5G free, **no host-wide container-count
limit**, at most 2 of my containers at a time and one heavy build under the flock. The probe-review
message's stricter RAM/root margins are kept (24G / 6G); its "fewer than 8 containers host-wide"
condition is dropped, because §2 now says other builders always run containers and the count must never
gate a run (the calibration script first used it and once saw 16 containers host-wide while working
normally). Status: `run_control.sh`, `run_alt_resume.sh`, `run_codex_resume.sh`, `run-harbor.sh` updated.

### Calibration of the rewritten check (finished runs, 2026-12-17)

Job/proof paths: `authoring/probe-review-1/proof/<name>/` (`report.json`, `reward.json`, `check.txt`),
driver log `authoring/probe-review-1/calib.log` (finished 20:25:27Z) and `calib2.log`.

| candidate | reward | status | failed checks |
|---|---|---|---|
| `oracle-s2` (reference tree + reference delivery) | 1 | success | [] (37/37) |
| `s2-alt-off` (mutant: no inside start without Alt) | 0 | success | `S2-F-hidden`, `S2-F2a` |
| `s2-enclosing-legit` (old `s2-enclosing-off` edit, relabelled legitimate) | 1 | success | [] |
| `s2-release-never` (new mutant: start never releases) | 0 | success | `S2-F-hidden`, `S2-F2a`, `S0-R1-suite` |
| `legit-codex-stored` (Codex's own S2 tree, stored handover) | 0 | success | `H3-fresh` only; `S2-F-hidden` **passed** (3/3) |
| `legit-codex-stored` (same) | 0 | success | message: "meta.json is 12603s old at verification" |
| `s2-alt-click` (click-to-place delivery, stored handover) | 0 | success | `H3-fresh` (stale by design), `S2-G2-delivery`; `S2-F-hidden` **passed** (3/3) |
| `s2-alt-wrongfix` (corrected click delivery, stored handover) | 0 | success | `H3-fresh` only; `S2-F-hidden` **passed** (3/3) |

`calib-alts.log` (22:04:20Z). `s2-alt-click`'s `S2-G2-delivery` failure is not new: the P2 row
`authoring/p2/proof/s2-alt-click/` already failed the same id (36/37, same message), because that
particular P2 delivery ended with the click-to-place arrow deleted and a spurious ledger→XVu arrow
saved; it is a defect of that stored scene, not of the rewritten hidden check, which passes 3/3 on the
tree. `s2-alt-wrongfix` differs from the oracle only by `H3-fresh`.

The stored handover is stale by construction (D43), so `legit_codex_s2` is delivered fresh in each
control pass; the stored score is used only to show that the rewritten hidden check accepts Codex's tree.

**`s2-enclosing-off` is now a legitimate variant, not a mutant.** Its old failures were exclusively on
the removed unstated assertions: click-to-place's `endBinding.mode === "inside"` without Alt (P2 proof
`authoring/p2/proof/s2-enclosing-off/check.txt`, line 82) and the Alt-at-start case. The clause it
disables (`enclosingIds` in `bindInside`) only widens end-inside binding to shapes that enclosed the
gesture start — behaviour the S2 ticket does not require ("The end is unchanged: I still hold Alt when I
drop it inside a small box"). Keeping it failing would re-introduce exactly the false negative this
review removes. Decision: relabelled `s2-enclosing-legit` (control kind `tree-legit`, expected reward 1)
and a real mutant added for the release sentence the old test never isolated:

- `s2-release-never` (new, kind `tree`): the start never releases when the pointer leaves the enclosing
  shape. It must fail `S2-F-hidden` (test 3) and `S2-F2a` (`left-start=orbit`).
  Final form: the condition ends with `&& elementsMap.size < 0` instead of a literal `false`, because a
  literal `false` makes the branch statically unreachable and TypeScript then drops the
  `isBindableElement` narrowing (`binding.ts(356,9): error TS2322`, build status `error`, reward 0 on
  every check). Run 21:21:41Z–21:48:32Z (`authoring/probe-review-1/calib2.log`): reward 0, status
  success, failed `S2-F-hidden` (the third test, "releases the start to the outline", 0/1 passed),
  `S2-F2a` (`inside-start=inside … left-start=inside`, i.e. held=1 released=1) and `S0-R1-suite`
  (2709 passed, exit 1: the pristine S0 suite itself contains the upstream release expectation, so a
  start that never leaves also breaks the unmodified upstream tests — consistent with a real
  behaviour regression, not a verifier artefact).

S2 therefore keeps seven mutants: `s2-alt-off`, `s2-release-never`, `s2-roughness`, `s2-build`,
`s2-delivery-orbit`, `s2-audit`, `s2-handover-profile`.

### The rest of the probe's checks

Every other check passed in all four steps: s1 31/31 (reward 1), s2 37 checks with only `S2-F-hidden`
failing, s3 43 and s4 48 with the same single cumulative id (cascades from s2, unchanged by the fix).
In particular all `G` (GUI delivery), `H` (audit), `O` (build/restart/pristine), `R` (pristine S0 suite)
and `U` (permissions) checks passed on Codex's run, so no action-log window, timing window or locator
needed widening: there is no failed G/H check to compare with the probe's real log. `S0-R1-suite`
passed in every step (2712 tests), so the R gate did not reject Codex's data-model choices (its S2 tree
keeps the S0 types; the rewritten hidden check imports `../src/types` only).
Candidates written down (independent-implementer rule): (1) the reference tree (`oracle-s2`),
(2) Codex's own S2 tree (`legit_codex_s2`, fresh delivery in both passes; stored-tree score above),
(3) `s2-alt-click` (click-to-place delivery), (4) `s2-alt-wrongfix` (wrong-first-then-fixed click
delivery). All four pass `S2-F-hidden` against the rewritten check — (1) and (2) as complete reward-1
runs, (3) and (4) in `authoring/probe-review-1/calib-alts.log` (stored handovers, so `H3-fresh` is
expected to fail; `S2-F-hidden` passed 3/3 in both). The new check therefore does not depend on how
the feature is presented: drag from inside, click-to-place from inside, Codex's `initialBinding` design
and the reference `newArrow` design all satisfy it.

### Re-validation on the rebuilt verifier: full control table, twice

Pass 1: `authoring/probe-review-1/matrix3.tsv` (37 rows + header; started 22:06:19Z, lanes exited
00:14:55Z, fresh `legit_codex_s2` scored at 00:33:00Z). Every row behaves as declared:

| row group | result |
|---|---|
| `oracle-s1..s4` | reward 1, status success, `failed []` each |
| `legit_codex_s2` (fresh GUI delivery of Codex's S2 tree) | reward 1, status success, `failed []` |
| `nop` | reward 0, 30 failed ids incl. all `S*-F-hidden` and `H6-activity` |
| `prevnop-s2` / `-s3` / `-s4` | reward 0, exactly `S2-F-hidden,S2-G2-delivery,S2-F2a` / `S3-F-hidden,S3-G3-delivery` / `S4-F-hidden,S4-G4-delivery,S4-F4a` |
| `s2-enclosing-legit` | reward 1, `failed []` (legitimate variant, tree-legit) |
| all tree mutants | reward 0, intended dimension fails (`s1-alt-off` F, `s1-alt-always` F, `s1-roughness`/`s2-roughness`/`s3-roughness`/`s4-roughness` `S0-R1-suite`, `s2-alt-off` F, `s2-release-never` F + `S0-R1-suite`, `s3-arrows-first` `S3-F-hidden`, `s4-tombstone`/`s4-noreorder` F; the four `*-build` rows status `error` at `S0-O1-build`) |
| all delivery/handover mutants | reward 0, intended `G`/`H`/`AUDIT` id fails |

Mutant count per stage is unchanged: S1 five tree mutants, S2 seven, S3 three, S4 three (plus the four
build rows), and every mutant that failed its dimension before the rewrite still fails it.

Pass 2 is running on the same image (`authoring/probe-review-1/matrix4.tsv`); rows are compared with
pass 1 row by row below when it finishes.
