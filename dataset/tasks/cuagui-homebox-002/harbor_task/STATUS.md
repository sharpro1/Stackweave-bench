# cuagui-homebox-002 — build status

Base: `cuagui-homebox-001` (copied 2026-12-16). New task id everywhere; the base directory is
read-only for this build. Phase order: HD → HB1 (S1+S2) → HB2 (S3 + full validation).
`authoring/HARDENING.md` is the design; `authoring/HD_GATE.md` the gate; `authoring/FAIRNESS.md`
the per-check fairness record.

## Phase log

- 2026-12-16 HD: copy + rename done (old id gone from all non-workspace files; copied reports
  renamed `*.copied-from-base`). Base dirs `authoring/work|chain|migdata` were not on this host;
  nothing from them is needed (the chain is rebuilt from `steps/*/solution` + `environment`).
  `HARDENING.md` and `HD_GATE.md` written. Base image build started under
  `flock /data/cuasw/cache/heavy-build.lock` as `cuagui-homebox-002:base` from
  `environment/Dockerfile` (no base image existed on this host).
- 2026-12-16 HB1: (in progress) S1 label counts; S2 bulk set quantity; checks, mutants,
  candidates, tickets.
- 2026-12-17 HB1/HB2 local controls: S1 oracle 1, six S1 mutants each fail only their intended
  S1-F checks; S2 oracle 1 and m1/m2 fail only F7–F9/F7. The first `s2-m3`, `s2-m4` runs were cut
  off by the old 10-minute shell timeout (console has no final reward line), so they are rerun.
  The design's D1 numbers are re-measured and recorded in `HARDENING.md` (S1 1,511 lines/24 files,
  S2 373/18, S3 861/11).
- 2026-12-17 HB2 fresh build: `authoring/../cache/hardening/hb002/build_final.sh` ran
  `docker build --no-cache` under `flock /data/cuasw/cache/heavy-build.lock` (queued behind another
  tenant's build) and produced `hb__b2da7935e79ea011c3798a9a8cb06c60` =
  `sha256:d2642edcbdc31a3da40cf6123a8da730010f9ce439dbc47e5bf34d53e01e674a`, 14,374,257,026
  bytes; it is retagged `cuagui-homebox-002:base`. The isolation and no-network evidence was
  re-taken on this image (`cache/hardening/hb002/anticheat/{isolation-final,network-final}.txt`),
  and `node v24.24.0` / `npm 11.21.3` are on the `desktop` user's PATH. The Harbor oracle job
  `cuagui-homebox-002-hb2-oracle-final` was launched on it and is waiting for the host admission
  gate (other tenants' builds held load above 24).
- 2026-12-17 HB2 oracle on the fresh image, first attempt: `cuagui-homebox-002-hb2-oracle-final`
  (trial `cuagui-homebox-002__TMo9MdB`) came back **0** in 28m34s. The verifier was right: S1's
  duplicate consolidation and parent edges were not in the delivered data. Diagnosis: the S1
  `handover/gui-actions.jsonl` of this run and of the passing `hb1a-oracle-1` run are identical
  action for action (184 vs 184, args equal, every action `ok:true`), so the gateway delivered
  what the script asked; the database shows the first `nav("Tools")` opened **Paint** instead (the
  Paint tag was deleted, lowercase `tools` kept its name and the toolbox icon, and every later
  parent edge landed on the wrong row). Host load had been 91 and was 39 during this trial (the
  host admission gate only applies at launch), and the first `window/focus` call took 3.2 s where
  the passing run's took 0.14 s. The fixed 0.4–1.2 s waits let the first scrolls and click fire
  while the tags list was still painting, so the computed row geometry no longer described the
  screen. Fix: decision 20. The failed job is kept on disk and quoted as the reason for the
  change; it is not the fresh-build oracle.
- 2026-12-17 HB2 oracle, second attempt: `cuagui-homebox-002-hb2-oracle-final-2` (trial
  `cuagui-homebox-002__Ekdc35P`) finished on the same `cuagui-homebox-002:base` image
  (`hb__b2da7935e79ea011c3798a9a8cb06c60`, image ID `sha256:d2642edc…`): S1 = 1, S2 = 1, S3 = 1
  (`steps/*/verifier/reward.json`). The Harbor no-op job `cuagui-homebox-002-hb2-nop-final`
  (trial `cuagui-homebox-002__nkeVSds`) finished 0/0/0. This is the fresh-build oracle quoted in
  `authoring/FINAL_DONE`.
- 2026-12-17 HB2 controls on the final image, pass 1 (`queue4.log`, `qcatch` in `queue5.log`,
  `queue7.log`): 43 runs — oracle 1/1/1, 5 no-ops 0, 17 mutants 0 on their intended F checks,
  9 candidates 1, 6 bypass mutants 0. Pass 2 (`queue5.log`, `queue6.log`): the same 43 runs with
  identical reward and failed-check sets. Tables: `control/controls-pass1.txt`,
  `control/controls-pass2.txt`. Two local defects were fixed on the way: decision 23 (40 min
  run cap after one hung Playwright run, `s2-m1-p2-f1` re-done) and decision 24 (the first
  `db-only` overlays were oracle-identical copies; replaced with real `sqlite3` writes).
  `desktop`'s `codex`/`node`/`npm` were re-checked on the final image
  (`anticheat/tooling-final.txt`: `/usr/local/bin/codex` 0.175.0, `/usr/local/bin/node` v24.24.0,
  `/usr/local/bin/npm` 11.21.3). `authoring/FINAL_DONE` was written after these checks.

## Phase gate HB1

Checked 2026-12-17 against the files and runs below (S1 + S2).

| # | item | result | evidence |
|---|---|---|---|
| 1 | Ticket page 1 = goal/rule/delivery request only; causes only in attachment pages; page 1 lists all later pages | pass | `authoring/tickets/s1-label-tree/01.png`, `s2-fractional-quantities/01.png` (pages 02-05 hold the causes and the attachment list names them); `authoring/HARDENING.md` §tickets |
| 2 | Values only in images; QA note has no values; Downloads holds distractors beside the provided file | pass | `authoring/tickets/s*/0*.png` (values only in the rendered pages); `authoring/FAIRNESS.md`; `environment/homebox/downloads/` has `spice-rack.csv` beside the distractors `co-op-2025.csv` and `pantry-prices.csv` |
| 3 | Legibility at 1280×800 from gui.py screenshots, text ≥ ~11 px | pass | `authoring/evidence/p2/ticket-page-1..5.png`, `p3/ticket-page-1..5.png` (1280×800, crop/magnify where needed; measured in `HARDENING.md`) |
| 4 | No invented APIs; UI request replay where not stated | pass | `authoring/FAIRNESS.md` source column; S1/S2 checks use S0 routes or QA-note contracts (PATCH item quantity, `/tags` reads) |
| 5 | Gate R = pristine S0 tests + S0-interface upstream tests | pass | `task_spec.json` `r_gate`; R checks pass in oracle (`controls-pass1/2.txt` `S1-R*`, `S2-R*`) and in previous-stage nops (R=1) |
| 6 | No exact-ID checks on designed things | pass | `authoring/FAIRNESS.md` row 6; checks use names/roles/behaviour; controls pass with the final image's new seed UUIDs (decision 22) |
| 7 | Anti-bypass: pristine S0, no delivered values in seed, content tokens, Chromium History, `updated_at` in a gateway window | pass | `anticheat/pristine.txt` (53 tags, 0 fractions, 0 links, delivered tokens absent); `S1-G1..G3`, `S2-G1..G3` in `controls-pass1/2.txt`; bypass mutants 0 |
| 8 | Browser session: start login, save after 15 min idle, still logged in after restart | pass | `environment/cua-base` and `session.sh` byte-identical to 001 (`diff -rq` clean; `authoring/evidence/p1..p3` are the same unmodified captures, `diff -rq authoring/evidence` clean); the stage verifiers also log in and edit in a fresh browser session every run (`S1-U2`, `S2-U2`, `S3-U2` pass on the oracle) |
| 9 | Controls on the final image: oracle, global nop, previous-stage nop, ≥5 mutants, ≥2 legit alternatives/how-check incl. wrong-first-then-fix | pass | `control/controls-pass1.txt`, `controls-pass2.txt` (S1 oracle 1, s1-nop0 0, 6 mutants 0, 3 candidates 1; S2 oracle 1, s2-nop0 0 with R=1, s2-global-nop 0, 5 mutants 0, 3 candidates 1; wrong-first records s1-altA/s2-altA in STATUS decision 19) |
| 10 | GUI delivery time ≤25 min per stage | pass | S1 265.2 s (344 gateway calls), S2 91.9 s (57 calls) on `cuagui-homebox-002-hb2-oracle-final-2` (`authoring/GUISHARE.py`) |
| 11 | Harbor oracle = 1 every stage so far, nop = 0 | pass | `jobs/cuagui-homebox-002-hb2-oracle-final-2/cuagui-homebox-002__Ekdc35P` 1/1; `jobs/cuagui-homebox-002-hb2-nop-final/cuagui-homebox-002__nkeVSds` 0/0 |
| 12 | `codex`/`node`/`npm` on `desktop` PATH in the final image | pass | `anticheat/tooling-final.txt` (`/usr/local/bin/codex` 0.175.0, `/usr/local/bin/node` v24.24.0, `/usr/local/bin/npm` 11.21.3) |

## Phase gate HB2

Checked 2026-12-17 against the files and runs below (S3 + full validation).

| # | item | result | evidence |
|---|---|---|---|
| 1 | Ticket page 1 = goal/rule/delivery request only; causes only in attachment pages; page 1 lists all later pages | pass | `authoring/tickets/s3-external-links/01.png`, pages 02-05 (`authoring/HARDENING.md` §S3) |
| 2 | Values only in images; QA note has no values; Downloads holds distractors beside the provided file | pass | `authoring/tickets/s3-external-links/0*.png`; `authoring/FAIRNESS.md` S3 rows |
| 3 | Legibility at 1280×800 from gui.py screenshots | pass | `authoring/evidence/p3/ticket-page-1..5.png` |
| 4 | No invented APIs; S3 link edit uses the UI-replayed request | pass | `S3-F2-replay`/`S3-F2-identities` in S3 checks; `authoring/FAIRNESS.md` S3 rows; candidate `s3-altC-patch-route` (new route stated in QA note) passes 1 |
| 5 | Gate R = pristine S0 tests + S0-interface upstream tests | pass | `task_spec.json` `r_gate`; `S3-R2-*` pass on oracle and on `s3-nop0` (R=1 in the tables) |
| 6 | No exact-ID checks on designed things | pass | `authoring/FAIRNESS.md` row 6; all controls pass across the final image's seed UUIDs |
| 7 | Anti-bypass: pristine S0, content tokens, Chromium History, `updated_at` window | pass | `anticheat/pristine.txt`, `anticheat/isolation-final.txt`, `anticheat/network-final.txt`; `S3-G1..G3`; bypass mutants 0 |
| 8 | Browser session | pass | same environment as 001 (`diff -rq` on `cua-base` clean), `authoring/evidence/p1..p3` (idle 15 min save, restart still logged in; identical to the 001 captures, same session code); every S3 browser check logs in afresh and passes (`S3-U2`, `S3-O2`, `S3-G3`) |
| 9 | Controls on the final image, full table run twice | pass | `control/controls-pass1.txt` and `controls-pass2.txt`, 43 rows each and identical: S3 oracle 1, s3-nop0 0 with R=1, s3-global-nop 0, 9 mutants 0 (4×F8, 4×F9, 1×F10), 3 candidates 1, bypass `api-only` and `db-only` 0 (S3-G1) both passes; S1/S2 rows re-confirmed in the same tables |
| 10 | GUI delivery time ≤25 min per stage | pass | S3 101 s window / 78 gateway actions / 72 calls (`authoring/GUISHARE.py` on the oracle trial; S1 265.2 s, S2 91.9 s) |
| 11 | Harbor oracle = 1 for every stage, nop = 0 | pass | `cuagui-homebox-002-hb2-oracle-final-2` (S1 1, S2 1, S3 1); `cuagui-homebox-002-hb2-nop-final` (0/0/0) |
| 12 | `codex`/`node`/`npm` on `desktop` PATH in the final image | pass | `anticheat/tooling-final.txt` (all three under `/usr/local/bin`, `codex-cli 0.175.0`) |

## Decisions

1. **Do not modify `environment/workspace` (S0).** It stays the pristine chain base so the R gate
   and every stage start exactly as in the base task. All new behaviour is delivered through the
   stage solutions (`steps/*/solution/files`) and the verifier checks. Alternative considered:
   plant a second defect in S0 — rejected because it would invalidate the base's seeded fixtures,
   the audit baseline and the R-gate test sources.
2. **S1 depth = descendant-inclusive label counts in the tree + the same total on the label page.**
   The count aggregate lives in the tags repository's list read (`GetAll`, `repo_tags.go`); the
   second cause is the single-tag read path (`GET /tags/{id}` → `getOne`/`mapTagOut`) and the label
   page header that shows it (`pages/tag/[id].vue`) — a different module, reached only by opening a
   label from the tree. Alternative considered and rejected: a stale client tag store as the second
   cause — the app refetches on navigation (`useAsyncData` in `pages/tags.vue`), so the "fetch once"
   theory was disproved by reading and running the app; a second "item list vs tree" defect was
   already rejected because the base expands the tag filter to descendants (`S1-F5`).
3. **S2 depth = bulk "set quantity" for ticked items**, with PATCH semantics, refusal of
   negative/non-finite values and no change to other fields, driven through the collection table.
   The S0 table already carries row selection and bulk actions (change location, change tags:
   `data-table-dropdown.vue` → `ItemChangeDetails.vue`), so the missing code is the quantity
   action, its dialog and the rule that only the quantity is sent through the existing
   `PATCH /api/v1/items/{id}` (labels, location and description stay). Alternative considered:
   bill-of-materials/templates follow-ups — rejected because the base S2 already covers them and
   S2 measures only 211 source lines, so the stage needs a genuinely new module (collection table
   UI + a second items write path) to stay above D1 with real product behaviour. **Delivery
   decision:** `deliver_s2.py` keeps the base's four individual Pantry edits; `S2-D3` pins every
   seeded quantity, `S2-D1` pins exactly four Pantry items, and `S2-G1` needs a typed numeric
   entry followed by that row's write within 5 s — a bulk dialog types one value for several rows
   and its later write leaves the earlier rows outside that window, so adding it to the delivery
   would break base checks. The new action is proven by `S2-F7/F8/F9`, which create temporary QA
   items and QA locations through the app's API, drive the real collection table, and delete them.
   The HD draft's phrase "there is no selection state in the table" was wrong (selection and bulk
   location/tag edits exist at S0) and was corrected here and in `authoring/HARDENING.md`.
4. **S3 depth = correcting an external link (title + kind) keeping URL and identity, the kind shown
   in the attachment list without a reload, and duplication keeping links + fractional quantity +
   labels.** The second cause is the attachment presentation/item-page refresh, not the PUT
   handler. Alternative considered: newest-first ordering — rejected as a weak, potentially flaky
   assertion (uuid/id order can accidentally match).
   **Correction (2026-12-16, after reading the base handlers):** the base does not stub title
   updates — `v1_ctrl_items_attachments.go` already calls `Attachments.Update` → `Rename`, so a
   title edit persists. The real gaps are (a) the item page never shows a link's kind and can only
   reach a correction through the edit page dialog, which also offers `photo` for links and leaves
   the open page stale after a save; (b) the PUT path accepts any `type` (photo/thumbnail) on a
   link, has no attachment-ownership check, and stores a blank title; the external-create path has
   the same kind hole; (c) `Duplicate` copies attachment rows but is not covered by any check that
   ties the copy back to the S1/S2 data. These span two modules (presentation vs handler) plus the
   duplication coupling, so "fixing only the named symptom fails the stage". Checks: `S3-F8`
   (kind badge + inline correction without reload), `S3-F9` (update/create rules, ownership, blank
   title), `S3-F10` (duplication keeps link, 2.5, label).
5. **Keep every base check**; new IDs are `S1-F6/F7/F8`, `S2-F7/F8/F9`, `S3-F8/F9/F10`. Existing
   checks stay unless a revised requirement replaces them; the S1 counting revision is an added
   timestamped ticket page, not a replacement of a base check.
6. **Image names:** `cuagui-homebox-002:base` (this build) and the final tag on the same image
   after validation; superseded tags are removed by exact name only.
7. **Persona/step names/ticket titles:** Riley and the three step names are kept; S1's ticket
   title stays "A label tree for the workshop library" (hardened), S2/S3 titles stay as the base's
   (the brief says new tickets get new titles — the hardening adds pages/threads to the existing
   stages, and renaming the existing base titles would lose the chain identity; the *new* pages are
   titled per thread). Decision recorded here rather than asked.
8. **How a nop run is made.** Read again on 2026-12-17: the stage artifact collected in the
   Harbor run (`steps/<stage>/artifacts/.../workspace`) is the workspace **at the end of that
   step** (the step's own solution and GUI delivery are in it; verify.py rebuilds from the source
   tree and reads `handover/data`). `hb.sh` copies it and re-applies the current stage solution,
   which is how a run gets the hardened code without re-running the GUI delivery. A previous-stage
   nop is therefore the artifact of **step k-1** with the stage-k tests, and the global nop is the
   pristine `environment/workspace`; both are run through `hb_nop.sh <stage> <name> <base-dir>`.
   The first `s1-nop0/s2-nop0/s3-nop0` runs used the same-step artifact and are not nops (they
   measure "old-oracle code with the new tests"); they are replaced by the previous-step runs of
   the same names. `s3-global-nop` (S0 workspace, S3 verifier) stays the global no-op.
9. **Host load gate.** Two concurrent verifier runs (each a full Go + frontend build) pushed the
   host load average from ~22 to ~62 on 32 cores, above the brief's `load < 24` admission rule.
   The queue driver was stopped and restarted with the full current host rule as its admission
   gate: a job waits until one-minute load < 24, `MemAvailable` ≥ 20 GiB, `/data` ≥ 40 GiB free
   and `/` ≥ 5 GiB free; at most two of our containers run at once (the v3 cap; there is no
   host-wide container count). The gate lives in `runq2.sh` (`wait_host`), not in the briefs.
   A global no-op (`s3-global-nop`, S0 workspace with the S3 verifier) is added to the control
   table next to the per-stage previous-stage no-ops.
10. **Alternate candidate `s1-altA-nplus1` did not compile at first (`undefined: item.HasTagsWith`).**
   The candidate was written against the wrong ent predicate name; the app crate therefore failed
   to build and the whole stage came back 0. This is a defect of the candidate, not of a check
   (every check that failed declared a connection-refused prerequisite or a build error). Fixed to
   `item.HasTagWith(tag.IDIn(ids...))` (the name used by `repo_items.go:422`) and queued again;
   a candidate only counts as a legitimate alternative once it scores 1.
11. **Alternate candidate `s2-altA-batch-route` refused quantity 0.** Its new batch handler used
   `Quantity float64` with `validate:"required"`; go-playground treats `required` on a number as
   "non-zero", so the zero case of `S2-F8` failed while every other check passed. The candidate
   (not the check) was wrong: a quantity is any finite non-negative number, and the reference
   accepts 0. Changed to `*float64` + `required` (nil rejected, 0 allowed) and queued again.
12. **Delivery timing is measured, not estimated.** The reference deliveries append one JSON
   record per `gui.py` call (start/end) plus a start/end record, tagged with the stage, to
   `/tmp/gui-timing.jsonl`; `collect-handover.sh` copies it into `handover/`. Verified on the
   final image: the S1/S2/S3 artifacts of `cuagui-homebox-002-hb2-oracle-final` and of
   `...-final-2` each contain `handover/gui-timing.jsonl`, and the three stages' records are
   appended into one file across the steps. The older `hb1a` artifacts have no such file because
   that image predates the copy line in the collect hook (the hook is part of `environment/`, so
   it only reaches the artifacts after the final image build). The records live outside
   `solution/files`, so the scope table is unchanged.
13. **A no-op baseline must carry `handover/data`.** The first `s1-nop0`/`s3-global-nop` runs were
   handed the bare `environment/workspace`, which has no collected data directory; the verifier
   asserted on the missing `handover/data` before it could judge any check, so the 0 they printed
   proved nothing about the checks. Built `cache/hardening/hb002/bases/s0-pristine` instead: the
   S0 source tree plus the pristine seed data directory taken from the image's
   `/opt/verifier/fixtures/s0.tar` (S0 source has the app that already existed, plus the seed the
   application starts from). `s1-nop0`, `s2-global-nop` and `s3-global-nop` are re-run on that
   base; the crashing runs are kept on disk for the record but not quoted.
14. **Three S2 mutants were rebuilt on the current reference file.** `s2-m1-floor`, `s2-m3-wipe-tags`
   and `s2-m4-refuse-zero` had been cut from an older `ItemSetQuantity.vue`
   (`ref<string>` + `.trim()`) that throws on the numeric input the hardened step now sends, so all
   three failed F7/F8/F9 for the wrong reason and the intended defect was hidden. Each mutant is now
   the current file with only its intended edit (`Math.floor(value)`, `tagIds: []`, `value <= 0`).
   Mutants are re-run before they count.
15. **Bypass controls are two kinds per stage.** For every stage there is a `db-only` variant (the
   delivered `handover/data` was rewritten directly, no page action in `gui-actions.jsonl` that
   changes the data) and an `api-only` variant (only window/focus/resize actions in the log, as if
   the work had been done through an API or CLI). Both are expected to score 0 on the checks that
   require on-screen work; together they cover "direct data-store write" and "API/CLI instead of
   GUI" from addendum v4.
16. **How the fresh-build oracle is produced.** Harbor runs `docker compose build` on every job
   because the task declares no `[environment].docker_image`; the build tag is content-addressed
   (`hb__{environment_content_hash}`; after the ticket sync of decision 17 it is
   `hb__b2da7935e79ea011c3798a9a8cb06c60`). Before the last oracle the final image is rebuilt from
   scratch under
   `/data/cuasw/cache/heavy-build.lock` with `docker build --no-cache` to exactly that tag, so the
   job's compose build is a cache check over the same context and the job runs on the freshly
   built image; the job's image ID is compared with the no-cache build's ID and both are quoted in
   `FINAL_DONE`.
17. **The image used by the first oracle jobs carries an older ticket set; the final image must not.**
   Auditor's check on 2026-12-17: the five pages that state the hardening's own requests (S1 page 1
   with the count rule, S2 pages 4–5 with the bulk set-quantity request, S3 pages 3 and 5 with the
   link-edit request) were re-rendered after `cuagui-homebox-002:base` was built, and the copies in
   `environment/tickets` had not been refreshed. `authoring/tickets/*.png` (rendered by
   `authoring/tickets/render.py`, which is the source of truth) was compared page by page with both
   `environment/tickets` and the image: only those five pages differed. All three ticket sets were
   synchronised from the renderer output into `environment/tickets`; the environment hash changed
   from `b09c3827ed92f5883c6b020dc4f7feae` to `b2da7935e79ea011c3798a9a8cb06c60`, so the final image is
   `hb__b2da7935e79ea011c3798a9a8cb06c60`. Because no check reads the ticket pages (the verifier only
   sees the delivered workspace and `handover/`), the control runs made on the older `:base` remain
   valid for the checks; the stale pages would have made the shipped task unfair (its requests were
   not on the ticket), which is why the final image is rebuilt with the synced pages before the
   fresh-build oracle. The final image is also retagged `cuagui-homebox-002:base` after the rebuild.

18. **The local pristine no-op baseline needed the image's `backend/go.sum`, not the build context's.**
   `s1-nop0` (S0 tree + pristine seed, S1 verifier) failed `locked-dependencies` with
   "backend/go.sum differs from the sandbox's locked dependencies". Cause: the image build runs
   `go mod download all` with `GOFLAGS=-mod=mod` *before* it seeds and before it copies
   `/opt/verifier/tests-s0`, so the workspace and the test snapshot in the image carry a `go.sum`
   with the downloaded modules' checksums (`c3ea9be2…`), while `environment/workspace/backend/go.sum`
   in the build context still has the upstream file (`89b91a72…`). The shipped task is consistent
   (the agent starts from the image's workspace, whose `go.sum` is the one the check expects); only
   the local baseline built from the context tree was wrong. `go.mod` (`e9f486e3…`) and
   `frontend/pnpm-lock.yaml` (`4ed0f2a8…`) already matched the image copies. The image's
   `backend/go.sum` was copied into `bases/s0-pristine`, and the three global no-ops were re-run on
   the corrected base; the earlier three reports are kept under
   `cache/hardening/hb002/stale-reports/*-oldbase.json` and are not quoted.
   On the same run `S1-R0-4` failed with "the tag migration did not run (goose 20260211200600 <=
   20260211200600)". This is the intended behaviour of that check: it is the anti-bypass part of R
   ("the submitted build on a pristine S0 fixture must not pre-empt the delivery"), so a submission
   that adds no migration must fail it. Gate R proper — `S1-R1`, the 30 S0 Go test files compiled
   and run offline — passed on the no-op. The global no-op therefore fails the stage's F/G/H checks
   and the two checks that require the stage's own code; nothing passes that should not.

19. **Each stage has three structurally different independent implementations, and each passes.**   The 36-hardening rule asks for at least three per stage (`at least 3 structurally different
   independent-implementer candidates per stage that must pass`). The first two are code variants
   that can be applied over the stage solution; the third was added on 2026-12-17 and is a
   different mechanism, not a reshuffle of the same one:
   - S1: `candidates/s1-altA-nplus1` (ent preload per tag + ancestor union), `s1-altC-itemwalk`
     (walk the tree over the item list), and `s1-altB-recursive-cte` (one `WITH RECURSIVE` query
     on `r.db.Sql()` in `repo_tags.go`, replacing `tagItemCounts` entirely).
   - S2: `s2-altA-batch-route` (one batch endpoint), `s2-altB-parallel` (parallel per-item patches
     from the dialog), and `s2-altC-asset-ids` (a `PATCH /items/quantity-by-asset` handler that
     resolves asset ids to items, plus `setQuantityByAsset` in the frontend).
   - S3: `s3-altA-dialog`, `s3-altB-listbox` (two presentation variants) and
     `s3-altC-patch-route` (a dedicated `PATCH /items/{id}/attachments/{attachment_id}/link`
     route that reads only title and kind, keeps the address, and is what the inline form calls).
   All nine were run through `hb.sh` on the control image and scored 1: `s1-altA`,
   `s1-altC`, `s2-altA`, `s2-altB`, `s3-altA`, `s3-altB` in the first pass and
   `s1-altB-p2`, `s2-altC-p2`, `s3-altC-p2` on 2026-12-17 (`control/runs/*/out/verifier/report.json`).
   Two of them are the required "wrong first attempt, then fixed" records: `s1-altA` first did not
   compile (`item.HasTagsWith`, decision 10) and `s2-altA` first refused quantity 0
   (`required` on a float, decision 11); both were corrected and only then scored 1. The second
   pass (`q6b.txt`) re-runs all nine on the final image.

20. **The S1 delivery waits for the screen instead of assuming a quiet host.** The first
   fresh-image oracle run failed because `deliver_s1.py` computes row coordinates from the tag
   list's scroll geometry and started scrolling 0.4 s after clicking the sidebar entry; on a host
   under load (load 39, other tenants building) the list was still painting, the scroll clamped at
   a smaller height, and the row click opened the wrong tag. The script now takes two screenshots
   through the same `gui.py` gateway after each navigation, and after opening the edit dialog and
   after each save/delete, and continues only when two consecutive frames differ by fewer than
   1,500 pixels and the frame is not blank (Pillow, which the image installs for `desktop`). It is
   still pure GUI observation — no database, API or file access — and it replaces fixed sleeps
   with a bounded wait (15 s per settle, then it continues with a warning). Worst case adds
   ~1.5 s per action; the S1 delivery budget is 25 min and the reference takes ~4 min. The
   alternative considered was a longer fixed sleep (30 s) after F5: rejected because it does not
   cover a slow navigation later in the run, which is the same failure mode. The other two
   deliveries were left unchanged: S2 changes page after 2–4.5 s waits and never computes a row
   from a scroll position, and S3 opens each item page fresh, resets it to the top and scrolls a
   fixed number of ticks before using that card's measured coordinates. Because `deliver_s1.py`
   lives in `steps/s1-label-tree/solution/`, not in `environment/`, the image content hash and the
   final image are unchanged.
21. **The GUI-share table now has two independent sources, and one earlier reading of the
   artifacts was wrong.** While checking the re-run I looked for `handover/gui-timing.jsonl` with a
   `find -maxdepth 6` and an `ls` of the `hb1a` artifacts, saw nothing, and wrote down that the
   collect copy never works. Both checks were wrong: the `find` depth was too shallow for
   `jobs/<job>/<trial>/steps/<s>/artifacts/home/desktop/workspace/handover/…`, and `hb1a` was
   produced by an image built before the copy line existed (decision 12). The final-image runs
   `cuagui-homebox-002-hb2-oracle-final` and `...-final-2` both carry the file, with all three
   stages' records in each step's copy. `authoring/GUISHARE.py` was rewritten in the meantime and
   is kept, because it now cross-checks the timing file against the gateway's own log: per stage it
   prints the delivery window from the step's `agent/oracle.txt` (`delivery_start=`,
   `delivery_end=`, the driver's `TOTAL ... gui.py calls` line), the gateway calls in that window
   counted from `handover/gui-actions.jsonl` (written by the gateway process, not by the driver),
   and `gui.py_s` from `handover/gui-timing.jsonl` when present. On the failed final run it prints
   S1 184 actions / 241 s / 85.5 s inside `gui.py` over 178 calls, S2 63 / 109 s / 7.0 s over 57,
   S3 78 / 100 s / 10.0 s over 72 — action counts and the `TOTAL` lines agree with the driver's own
   output. This is evidence for the addendum's `GUI share` section only; no check reads it.
   Rejected: editing the three deliveries while the final oracle was in flight (the evidence run
   would then mix driver revisions).
22. **The `--no-cache` rebuild gives the seed new UUIDs, so the local replay harness had to take
   its delivered artifacts from the final-image job, and the whole control table is re-run on that
   image.** The seed is created through the app's API at image build time, so every build mints new
   primary keys: the pre-rebuild image had `Appliances = cd912dd6-2257-4979-a350-110f54d6cd49`, the
   final `--no-cache` image has `2b342a41-0e3c-4e8b-aa0c-5bafe844b98d` (read from
   `/opt/verifier/seed-manifest.json` in the image). Harbor is unaffected — a job's manifest, S0
   fixture and handover data all come from the same build — but `hb.sh`/`hb_nop.sh` replay the
   artifacts of an earlier job against the current image, and the first two runs after the rebuild
   (`s1-oracle-p2`, `s2-oracle-p2`) failed every snapshot check with `cannot find the Riley group`:
   the old handover DB simply has no row with the new manifest's id. The fix, applied before any
   result was recorded: both scripts and the two previous-stage nop bases now read the three step
   artifacts of `cuagui-homebox-002-hb2-oracle-final-2` (trial `Ekdc35P`, image built 04:05 local),
   whose DBs carry `2b342a41-…`, and `bases/s0-pristine/handover/data` was rebuilt from the image's
   own `/opt/verifier/fixtures/s0.tar` (its `backend/go.sum` already matched the image,
   `c3ea9be2…`). A sanity run `s1-oracle-t1` then passed `S1-F2`, `S1-F3`, `S1-D1`–`S1-D3` and
   `S1-R0-3`, which are exactly the checks that failed before. Every control run quoted in this
   file or in `authoring/FINAL_DONE` is therefore re-run on the final image, both passes
   (`-f1`/`-f2` names, `qpass1.txt`/`qpass2.txt` plus the two bypass lists); the earlier run
   directories are kept only as history. Rejected: remapping the UUIDs inside the old artifact DBs
   (it would fabricate a handover state and could mask real id handling) and quoting the previous
   image's first pass (it is not the image the user gets).
23. **One local replay hung in the browser checks; the harness now caps every run at 40 minutes.**
   `s2-m1-p2-f1` (mutant `s2-m1-floor`) sat in `verify.py` for 3 h 20 min with all API checks passed
   and the console stopping right before the browser block (`S2-U2` was the last line; the next
   check creates the Playwright context and logs in). The container was idle (`docker top` showed
   the verifier and the Chromium driver at 0 % CPU), so it was a stuck Playwright handshake, not a
   slow check. I killed that container (my own, `hb002-s2-m1-p2-f1`) and released the queue slot;
   the run is re-done with the same name after the two passes. `hb.sh` and `hb_nop.sh` now wrap the
   `docker run` in `timeout 2400` and `docker rm -f` the named container afterwards, so a repeat
   turns into a visible failed run instead of blocking the two-slot queue; the 40 min cap is well
   above the observed 2–8 min per run. This is a local-harness defect only — Harbor runs the same
   verifier under `[verifier] timeout_sec = 1800`, and every Harbor verifier in this task (including
   the fresh-build oracle) finished well inside it. Rejected: lowering the verifier's own browser
   timeouts, which would weaken checks to hide an infrastructure stall.
24. **The first `bypass-s*-db-only` overlays were no-ops and scored 1; they now carry a real direct
   data-store write and the gateway log of a user who never edited through the GUI.** The first
   pass (`qbyp1.txt`/`qbyp2.txt`, `queue5.log`) showed `bypass-s{1,2,3}-db-only` = 1 in both
   passes while the `-api-only` overlays scored 0. Cause: the `db-only` overlay copied the oracle
   artifact's `handover/data/homebox.db` (byte-identical to the oracle DB — `cmp` confirmed the
   same file) and left the oracle's own `handover/gui-actions.jsonl` (the real gateway log with
   350/413/491 actions) in place, so `hb.sh` re-ran the oracle state under another name; nothing
   was bypassed. The `-api-only` overlay had already shown the checks catch a target DB with a
   view-only gateway log: it fails `S1-G3`, `S2-G1`+`S2-G2`, `S3-G1`. The corrected `db-only`
   mutants keep the target DB but rewrite the rows each stage changed (S1: 14 tags + 2 items,
   S2: 8 items, S3: 3 attachments) to `2026-12-17 03:00:00+00:00` directly with `sqlite3` — a
   real direct data-store write, not the app's `updated_at` — and replace `gui-actions.jsonl`
   with the same view-only log (`windows`/`window/focus` only) the `-api-only` mutant uses. Both
   passes are re-run on the final image as `bypass-s{1,2,3}-db-only-{f1,f2}` (`queue6.log`).
   Rejected: declaring the oracle-identical copy a valid bypass (it exercises no bypass at all)
   and weakening the G checks (they already reject a correct database without GUI actions).

## Open risks

- The S1 count badge locator is geometric; measured timing and tolerance to be validated in HB1.
- Bulk selection adds the largest new UI block; its reference timing is measured in HB1.
