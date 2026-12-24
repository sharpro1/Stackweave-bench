# cuagui-homebox-001 — status

**Phase:** P0 (feasibility and design) — revised after operator review, complete
**Date:** 2026-12-11
**State:** stopped after the revised P0 as instructed; no task image, no Harbor run, no P1 work
**Deliverables:** `authoring/DESIGN.md`, `authoring/FAIRNESS.md`, `task_spec.json` (draft 0.1.0), this file

---

## 1. What was done

1. Read `40-common-fullstack.md`, `41-homebox.md` and the reference material (leafwiki task spec, builder notes).
2. Cloned upstream Homebox (AGPL-3.0) and materialised the chain in `authoring/chain`: `sw-s0` 9e32c7cd → `sw-s1` e8f21fbd → `sw-s2` a27b4722 → `sw-s3` 38fd58ac.
3. Built and tested every stage tag (Go build, upstream Go tests), built the Nuxt frontend at every stage, and started each stage's binary on the previous stage's **live SQLite database** to test migrations and the new behaviour (§3).
4. Folded #1392 into the S1 reference (patch saved, build verified) and hand-ported #1481 onto the pre-#1414 S2 code for S3 (build and tests verified); confirmed the port is needed because of `7600738b` (#1414).
5. Verified the S3 external-link semantics on the live S2 database: exact path storage, 302 Location, only `http`/`https`, `source_type=link` only, title defaults, kind fallback, persistence across restart, delete.
6. Checked the browser auth cookie names/lifetimes in source (opaque one-week token, four weeks with "stay logged in", survives app restarts) for the container-start login design.
7. Designed the persona, the seed (240 items, 47 tag rows at S0, dirty labels, Pantry fractions, Downloads CSV), the three tickets, the checks, mutants, legit candidates and the isolation model; wrote the deliverables.
8. **Revised the design after the operator's 11-item review** (changes per item in §7): reduced the S1 delivery, glyph-based icon checking, the pristine-S0 R gate, the data-only duplicate rule, the S2 page split and import tokens, `updated_at` G windows, D scope, and the browser-session proofs.
9. **Feasibility check 1 (offline ent codegen).** In a throwaway container with no network and the read-only module cache, added a `parent` edge to `Tag`, regenerated ent, built, and proved an agent-written goose migration applies on start (§2.1).
10. **Feasibility check 2 (reduced S1 GUI time).** Ran a scripted `gui.py` delivery of the reduced S1 data work against the S1 reference and verified the final DB (§2.2).
11. Cleaned up: removed my throwaway container `cuagui-homebox-001-p0-gui`; no background processes of mine remain.

**Constraints honoured:** no Harbor run, no task image, no model agents, no API keys printed or written, no Docker prune, no other containers/images touched, nothing written outside the task dir (and `/data/cuasw/upstream`, `/data/cuasw/jobs`), caches kept off `/`.

---

## 2. P0 feasibility checks (new in this revision)

### 2.1 Offline ent codegen + agent-written migration

Run inside the throwaway container, network none, module cache mounted read-only:

```sh
cd /home/desktop/workspace/backend
GOMODCACHE=/opt/homebox-deps/gomodcache GOPROXY=off GOFLAGS=-mod=mod \
GOTOOLCHAIN=local GOCACHE=/tmp/gocache CGO_ENABLED=0 go generate ./...
```

`go generate` runs:

```sh
go run -mod=mod entgo.io/ent/cmd/ent generate \
  --feature sql/versioned-migration ./schema \
  --template=./schema/templates/has_id.tmpl
```

Results:

| Step | Result |
|---|---|
| `go generate ./...` after adding the `parent` edge to `Tag` | RC 0, **5.63 s** |
| `go build -o ../dist/homebox ./app/api` | RC 0, **15.86 s** |
| agent-written `20261211000000_p0_probe.sql` | applied on app start |
| tags API after start | 200, with `parentId` and `icon` |
| module sums | `go.sum` gains four sums (cobra, pflag, tablewriter, runewidth); the workspace `go.sum` is agent-writable |

Go is pinned to **1.26.12**; Go 1.27 with `GOTOOLCHAIN=local` fails. ACCESS.md will name the exact command.

### 2.2 Reduced S1 GUI delivery timing

Scripted driver: `authoring/work/guis1/deliver.py`, only through the `/tmp/g.sh` gateway.

| Phase | Result |
|---|---|
| duplicate consolidation | 81.4 s, 63 calls |
| parent edges + icons | 178.0 s cumulative |
| **total** | **178 `gui.py` calls, 222.9 s (3.7 min)** |
| budget | 25 min |

The run did 9 parent edges (including depth-4 `Tools › Power tools › Drills › Cordless`), 5 icons, four 1–3-item merges (`tools` 3, `Tools ` 2, `office` 1, `holiday` 1), kept the separators and `Holiday lights` at root.

Final DB (`authoring/work/guis1/data/homebox.db`, re-queried at stop): **43 tags**, exactly one `Tools`/`Office`/`Holiday`, **9 parent edges**, **5 icons** (`toolbox-outline`, `tree-outline`, `laptop`, `lightbulb-outline`, `file-cabinet-outline`), no case/trim duplicates, and all non-duplicate associations preserved.

---

## 3. Chain check results

Tags (`authoring/chain`) and their construction:

| Stage | Tag commit | Date | Construction | Tree |
|---|---|---|---|---|
| S0 | `9e32c7cd7b24c1168180320c3ffa9aee4b82ac02` | 2026-03-19 | upstream #1382 merge (two parents) | `ab768de0…` |
| S1 | `e8f21fbd994dfdd6a22fb4f9e178cca854ba152b` | 2026-03-19 19:59:32 -04:00 | single-parent snapshot of the #1327 diff | `14617db0…` = upstream merge `e2f0d5f9066dd447ebcb0094b138329af4ef595d` tree |
| S2 | `a27b472235be7daf72668946f762b83559ffce12` | 2026-03-24 21:01:29 -04:00 | first-parent #1372 diff applied to `sw-s1`; merge metadata preserved | `8c8b5373…` (the upstream merge tree `c1366d58…` also contains unrelated main commits) |
| S3 | `38fd58ac663a996317b252b34f610ebb3eec4013` | 2026-12-10 (synthetic) | manual port of `82f76063e92e1e8f7f55dbd6dce3172dc0ea8382` (#1481) over #1414 | `2cc70b99…` |

Builds, tests and frontend:

| Stage | `go build ./app/api` | `go test ./...` | Nuxt `pnpm install --frozen-lockfile && pnpm build` | RC |
|---|---|---|---|---|
| S0 | 5 s | 4 s | 24.50 s (install 6.2 s) | 0 |
| S1 | 5 s | 3 s | 25.52 s (install 7.2 s) | 0 |
| S2 | 4 s | 4 s | 24.87 s (install 6.4 s) | 0 |
| S3 | 5 s | 4 s | 24.74 s (install 6.7 s) | 0 |
| S1 ref + #1392 | — | — | 17 s (warm `node_modules`) | 0 |

Migrations / live-data checks (logs in `authoring/migdata/`, evidence DB in `authoring/migdata/live-s0/`):

| Stage | Previous DB | Result |
|---|---|---|
| S1 | seeded S0 live DB | goose applied `20260215000000_add_tag_children.sql` in 2.46 ms; `icon` and `tag_children` added; existing items/tags preserved; parent edge set and read |
| S2 | seeded S0 DB migrated by S1 | goose reports `20260314103000`; the SQLite migration is a no-op comment; `2.5` is stored and read back; S1 data intact |
| S3 | S2 live DB | no migrations; external link `201` with exact path and `link/url`; `GET` 302 with exact Location; invalid scheme and unknown source rejected; restart persists; delete works |

Accepted upstream quirk: `DELETE` of an external link followed by `GET` returns 500 (`attachment not found`), not 404; no check asserts it.

---

## 4. Adaptations

1. **#1392 folded into the S1 reference** (`authoring/work/1392.patch`): the S1 chain tag (#1327) has no labels index, while the ticket requires a tree page. The patch applies cleanly and builds (17 s, RC 0). Operator decision Q5 accepts the fold; the check is behavioural (a reachable page showing the hierarchy).
2. **S3 is a manual port over pre-#1414 code**: #1481's diff conflicts with the entities refactor `7600738b` (#1414); the port includes the external handler, repo/service, routes, the frontend list/API and the seven upstream tests. Not the upstream merge tree. Q13 accepts this scope.
3. **Synthetic Add link form** (S3): upstream supports only drag/drop/paste; the ticket needs a form reachable without dragging. Accepted by Q1 with the ticket's labels and kinds.
4. **Synthetic full-path chip** (S3): revises the S1 ancestor-chip rule to one `Tools › Power tools › Drills › Cordless` chip; recorded in `updated_assertions`. Accepted by Q2; supersedes S1-G2 at S3.
5. **Negative quantity** (S2): requirement sourced from later upstream `68b55c95` but not shipped in the chain; the agent implements it. Accepted by Q15 and checked by behaviour.
6. **Offline Go test**: `TestValidateNotifierURL` resolves `example.com`; the image/verifier adds `93.184.216.34 example.com` to `/etc/hosts` (environment adaptation, accepted by Q3).
7. **Frontend build path**: `nuxt generate` → `.output/public` → `backend/app/api/static/public`; `run.sh` performs the copy and `CGO_ENABLED=0 go build`.
8. **Second seed user** (Morgan, separate group) used only for group-isolation checks; not in any ticket (accepted by Q8).
9. **Fixed start/build wrapper** `appctl restart`; dependencies are pre-installed read-only, so the agent needs no network.

---

## 5. Key design decisions after the review

**Persona and seed.** Riley Chen, EUR group, 240 items, 12 locations, 47 tag rows at S0 (15 tree labels + 6 defaults + 4 duplicate variants + 3 separators + 19 other user labels), legacy PDF/photo, Pantry of four items. The live `/app/data` and the root-only S0 fixture are identical. The browser is logged in at container start by injecting the real cookies into the gui profile; the password never enters the page.

**S1 — label tree.** Target: **9 parent edges**, **5 top-level icons**, data-only consolidation of `tools`/`Tools `/`office`/`holiday`, preservation of `Garden/Tools`, `Paint; Stain`, `Camping > Gear`, depth 5, cycle refusal, parent clear, ancestor filtering, a reachable labels page, and separate ancestor chips. The canonical rows `Tools`, `Office` and `Holiday` exist empty at S0; the ticket's rule is about this library's data, not a new app-level constraint. Icons are the MDI set the app already uses; a label stores the icon's name; the check compares glyphs (IoU ≥ 0.9, aliases accepted, filled/outline distinguished). GUI delivery measured at 178 calls / 222.9 s against the 25-minute budget.

**S2 — fractional quantities.** Target: 2.5/0.75/1.5/3.25 and Pantry €38.50 (receipt 39.25 superseded by the pasta correction), decimal forms/templates/CSV, zero allowed, negative/NaN/Inf refused, `spice-rack.csv` imported through the chooser. Ticket page 1 gives only "won't take anything but whole numbers" and the wrong total; the native `step` bubble appears on page 2. Four unguessable `HB.notes` tokens (e.g. `co-op batch 7731-K`) tie the imported rows to the Downloads file. H5 has two causes (integer storage + `step=1`) plus the `parseInt` CSV trap.

**S3 — external URL attachments.** Acceptance is option (b), UI plus replay: drive the Add link form, capture the request, find the URL field, replay hostile values; read exact storage from the rendered link's `href` (or an app URL that 302/307s to it). No `link/url` field name, mime type or enum value is asserted. Target: exact URLs, the Add link form, the awning correction and sewing withdrawal, one full-path chip, no network fetch.

**R gate.** Pristine S0 Go tests only (30 at S1; 28 at S2/S3 after excluding the quantity-typed templates/locations tests). `repo_tags_test.go` and `repo_labels_test.go` are excluded at every stage. The per-stage lists are `r_gate.R_S1|R_S2|R_S3` in `task_spec.json`. Hosts entry accepted.

**G checks and anti-bypass.** Each changed delivered row (tag, item, attachment) must have `updated_at` inside a window in which the gateway log shows input on the relevant page; no exact typed strings. The source audit also flags server code reading auth tokens/session rows outside the auth path, code writing DB contents to files, direct SQL/startup delivery, and hard-coded values or tokens. Every G/how check must pass two independent legitimate deliveries besides the oracle's `after.sh`.

**Browser session.** Created at container start; the cookie-writing headless context and the visible Chromium share `--user-data-dir=/home/gui/.config/hb-browser` and `--password-store=basic`; the Chromium policy must not clear cookies. P1 proves logged-in-at-start, an edit after 15 minutes idle, and still logged in after `appctl restart` with a rebuilt binary.

Full check tables, mutants and legit alternatives: `DESIGN.md` §3, `FAIRNESS.md`.

---

## 6. Operator decisions (binding for P1)

| # | Question | Decision |
|---|---|---|
| 1 | S3 Add link form (synthetic) | Accepted, with the labels and kinds as written in the ticket. |
| 2 | S3 full-path chip (synthetic H3) | Accepted; format ` › ` in root-to-leaf order; supersedes S1-G2 at S3. |
| 3 | Offline notifier test | `/etc/hosts` entry (`93.184.216.34 example.com`) accepted in image and verifier. |
| 4 | Gateway file-chooser logging | Import click + imported rows + per-row note token; chooser clicks appear in the log. |
| 5 | #1392 fold | Accepted; behavioural check (reachable page showing the hierarchy). |
| 6 | Icons | Check by MDI glyph from `node_modules` (IoU ≥ 0.9), not by string; sheet shows the exact glyphs. |
| 7 | Currency/locale | Parse the number; accept `38.50` and `38,50` with any `€` placement. |
| 8 | Second seed user | Accepted. |
| 9 | Stage budget | Reduced delivery (9 edges, 5 icons, four 1–3-item merges) is binding; 178 calls / 222.9 s measured; budget 25 min. |
| 10 | Seed size | Accepted; P1 measures seed time and DB size. |
| 11 | Browser session lifetime | As in leafwiki: create at start; same profile and `--password-store=basic`; prove the three cases in P1. |
| 12 | S3 no-fetch sink | Accepted; run in the same namespace. |
| 13 | S3 port scope | Accepted. |
| 14 | Legacy attachment regression | Must be proved on the S3 reference in P1 before the check is frozen. |
| 15 | Negative quantity source | Accepted (in the ticket); checked by behaviour. |
| 16 | Upstream frontend e2e | R gate = pristine S0 Go tests + verifier Playwright; no upstream frontend e2e. |

---

## 7. Changes per review item

| Item | Change |
|---|---|
| 1 | Offline `go generate` + build + goose migration proved (§2.1); exact command recorded in DESIGN §1.5, task_spec and ACCESS (P1). `go.sum` gains four sums; Go 1.26.12 pinned. |
| 2 | S1 delivery reduced to 9 edges, 5 icons, four 1–3-item merges; timed at 178 calls / 222.9 s (target ≤ 25 min) and final DB verified. DESIGN, FAIRNESS, task_spec and tickets updated. |
| 3 | QA note states the MDI set and that a label stores the icon's name; check compares rasterised glyphs (IoU ≥ 0.9), accepts aliases/identical glyphs and rejects filled vs outline; sheet shows exact glyphs. |
| 4 | S1 QA note states `parentId`/`icon` on tag create/update/out; `GET /items?tags=` kept. S3 uses option (b): UI + captured-request replay + rendered `href`/302; no `link/url`, mime or enum assertions. |
| 5 | R gate defined as pristine S0 tests + only S0/QA interfaces; `repo_tags_test.go` and `repo_labels_test.go` excluded every stage; templates/locations excluded from S2; per-stage lists `R_S1` (30), `R_S2` (28), `R_S3` (28) in task_spec; hosts entry accepted. |
| 6 | Duplicate rule worded data-only. DESIGN §2.2 states the empty canonical rows at S0 and the per-variant end state (3+2→Tools, 1→Office, 1→Holiday). No app-level enforcement required. |
| 7 | S2 page 1 keeps only "won't take anything but whole numbers" and the totals symptom; the native bubble appears on page 2 only. |
| 8 | `spice-rack.csv` rows carry unguessable `HB.notes` tokens; S2-D2 requires them; they appear in no ticket, workspace or handover; source audit flags hard-coded tokens. |
| 9 | S1-G3/S2-G1/G2/S3-G1 use `updated_at` windows tied to gateway input, not typed strings; source audit extended to auth-token/session reads and DB-to-file writes; two legitimate alternatives per how-check recorded. |
| 10 | D checks scoped to Riley's and Morgan's groups; extra agent-created groups tolerated; ACCESS.md (P1) recommends a dev instance for experiments. |
| 11 | Browser session created at start; same profile and `--password-store=basic`; policy must not clear cookies; three P1 proofs listed in DESIGN §2.3, FAIRNESS and task_spec. |

---

## 8. Host hygiene at stop

| Check | Value |
|---|---|
| load average | 2.16 (well below 24) |
| available RAM | 57 GB (≥ 24) |
| `/var/lib/docker` free | 312 GB (≥ 40) |
| `/` free | 9 GB (≥ 5) |
| running containers | 5 (`cuagui-zerobyte-001-p1-proof`, `p2s2-gui`, `cuagui-zerobyte-001-p1-b`, `cuagui3d-floodplain-002-hb2s12`, `cuagui3d-floodplain-002-hb2`) — all started by other builders, untouched; my `cuagui-homebox-001-p0-gui` removed |
| background processes started by this task | none |
| Docker prune / other images | none |

The `du` of `authoring/work` is a few GB (`s0`, `s1`, `s2`, `codegen/s0`, `guis1` source/probe trees); `s1ref` was removed. The chain repo's tags carry the same trees, so the work trees are disposable if P1 wants the space.

---

## 9. Evidence index

| Path | Content |
|---|---|
| `authoring/chaincheck.log` | per-stage Go build/test RC and timings |
| `authoring/migdata/seed_s0.sh`, `check_s1.sh`, `check_s2.sh`, `check_s3.sh` | seed and migration probes |
| `authoring/migdata/live-s*.log` | migration/live-data results (S1 2.46 ms; S2 no-op; S3 302/exact/delete) |
| `authoring/migdata/live-s0/homebox.db` | the seeded live DB used across stages |
| `authoring/work/1392.patch` | the folded tags-page patch |
| `authoring/work/s1ref-build.log` | S1 reference build (`BUILD_S=17 RC=0`) |
| `authoring/work/codegen/probe.sh`, `authoring/work/codegen/s0/` | offline ent codegen + migration probe (§2.1) |
| `authoring/work/guis1/deliver.py` | the timed S1 delivery driver (§2.2) |
| `authoring/work/guis1/gui-actions-p0.jsonl` | gateway action log captured before the throwaway container was removed |
| `authoring/work/guis1/data/homebox.db` | final S1-delivery DB (43 tags, 9 edges, 5 icons) |
| `authoring/chain` | the four stage tags |

---

## 10. Next phase (P1, not started)

1. Build the task image skeleton (users, permissions, `appctl`, GUI gateway, ticket viewer, collect/step-start hooks, seeded S0 live DB + fixture, browser-session entrypoint).
2. Assemble the full staged oracle (S1 reference + S2 + the synthetic S3 form/path chip) and implement the verifier; the S1/S2/S3 G windows and the icon glyph threshold are calibrated on the final image.
3. Prove in the real image: the three browser-session cases, `updated_at` on every G write path, the legacy PDF GET (Q14), the import tokens through the chooser, and the offline codegen command with the pre-seeded `go.sum`.
4. Freeze the seed manifest, CSV, receipt/ticket renders and Downloads hash; measure seed time and DB size (Q10).
5. Run the controls and calibration; Q1–Q16 are already resolved.

**STOP.** P0 ends here; no P1 work was started.

---

# Phase P1 — label tree (image, stage, proofs)

**State:** complete. Image `cuagui-homebox-001:p1b` (30720d9b17e9, 14.4 GB) is the final P1 image; the
superseded `:p1` image and the P1 probe containers were removed. No background processes of mine remain.

## Phase gate P1

| # | Item | Result | Evidence |
|---|---|---|---|
| 1 | Ticket page 1 = goal + rules + delivery request only; every cause on an attachment page; page 1 lists all later pages | pass | `environment/tickets/s1-label-tree/01.png` (rules; "Please do this on the live library"; "page 2/3/4" list), causes only on 02 (label sheet), 03 (correction), contract on 04 |
| 2 | Values only in images; QA note leak-free; Downloads distractors | pass (S1) / deferred to S2 | S1 needs no provided file; every label, edge and icon exists only on `02.png`/`03.png`; `04.png` states contracts, no values. Downloads distractors are introduced with `spice-rack.csv` in P2 and checked there |
| 3 | Legibility in a 1280×800 gui.py screenshot, embedded text ≥ ~11 px | pass | tickets rendered at 1280×800; body text 21 px, footer 15 px, sheet labels 21 px; viewed in the container's ticket window (`ticket.sh`) |
| 4 | No invented APIs: routes/fields/shapes exist at S0 or in a QA note; else UI/capture-replay | pass | `04.png` states `parentId`/`icon` on tag create/update/out and unchanged `GET /items?tags=`; all S1 checks use those; icon checking reads the rendered page + MDI glyphs from the app's own palette |
| 5 | R = pristine S0 tests + upstream tests on S0 interfaces/ticket contracts; hidden-test compat check recorded | pass | verifier deletes every `*_test.go` in the submission, restores the 30 `R_S1` files byte-for-byte from `/opt/verifier/tests-s0`, and adds only `zz_s1_compat_test.go`, which uses S0 symbols only: `TagCreate{Name,Description}`, `Tags.Create(ctx,gid,TagCreate)`, `Tags.DeleteByGroup(ctx,gid,id)`, `TagOut.ID`; oracle job `…-p1-oracle2` R=1 (`/logs/verifier/go-test.log`). Recorded in `task_spec.json` `r_gate.compat_shim` |
| 6 | No exact-ID checks on agent-designed things | pass | edges/icons/duplicates checked by name, glyph and ordering; no check pins an agent-created tag id or a new page route; the only ids used are seeded fixture ids |
| 7 | Anti-bypass: final build on pristine S0 fixture, no delivered values there; provided-file tokens; Download origin via Chromium History; changed rows' `updated_at` in a gateway window | pass (S1 parts) | O1 starts the submission on `/opt/verifier/fixtures/s0.tar` and serves exactly the 47 S0 label rows; D1/D2 read the live handover DB; G checks require each changed tag's `updated_at` inside `[first/last gateway action on its page]` (the `mutG_log` mutant fails S1-G3); token/Download-History parts arrive with the S2 CSV |
| 8 | Browser session: created at start; edit saves after 15 min idle; still logged in after `appctl restart` with a rebuilt binary | pass | proofs below, images in `authoring/evidence/p1/` |
| 9 | Controls on the final image: oracle, global nop, previous-stage nop, ≥5 mutants/stage, ≥2 legit alternatives/how-check incl. wrong-first-then-fix | pass | oracle 1.0; global nop 0.0; previous-stage nop = the S1 verifier against the untouched workspace (the `nop` trial, 0.0, fails F/D/G); 7 mutants each fail exactly the intended dimension; `alt1` (different order/merge strategy) and `alt2` (wrong icons first, then corrected) both pass; full table twice: `jobs/cuagui-homebox-001/controls-pass1.txt`, `controls-pass2.txt` |
| 10 | Scripted GUI delivery ≤ 25 min, recorded | pass | reference 212.1 s / 178 gui.py calls; alt1 221.1 s / 187 calls; alt2 211.6 s / 192 calls (all far below 1500 s) |
| 11 | Harbor oracle 1 for every stage so far; nop 0 | pass | job `4ee2e977-854f-4182-b567-7155f24bfffa` (`cuagui-homebox-001-p1-oracle2`) reward 1.0; job `6f524871-f009-464b-8d1d-90bfe335f38c` (`cuagui-homebox-001-p1-nop`) reward 0.0; pre-fix job `56392ce8…` (oracle) aborted at artifact upload on `./frontend/dist` absolute symlink before running the verifier — fixed by excluding `./frontend/dist` in `task.toml` |

## Browser session and legacy-download proofs (P1 item 8 / Q14)

All through the real desktop in `cuagui-homebox-001:p1b` (X, fluxbox, Chromium `--app`, `gui.py` gateway);
the session is created at container start by the entrypoint (cookie seeding, same profile, no page password).

| Proof | What was done | Result | Evidence |
|---|---|---|---|
| (a) logged in at start | container up; screenshot of the item page without any login step | logged in as Riley, edit page reachable | `authoring/evidence/p1/pre-edit-0413.png`, `pre-edit-0414.png` |
| (b) edit saves after 15 min idle | last gateway interaction 04:27:55; at 04:44:40 (16 m 45 s later) edited Oil Can quantity to 3 and saved | DB row `Oil Can|3|2026-12-11 04:44:43.039…`; gateway log shows the clicks/writes; no re-login | `idle-save-0444.png` (+ first attempt `idle-save-0443.png`), log excerpt in this file's table below |
| (c) still logged in after `appctl restart` with rebuilt binary | `appctl restart` 04:46:28 → 04:46:54, RC 0 (Nuxt + Go build), health 200; F5 in the surviving app window | app still shows Riley's data, no login page; `/tmp/app.log` shows `appctl build`/`appctl start` | `authoring/evidence/p1/restart-f5.png`; `gui windows` → `* Oil Can [app: Chromium]` |
| Q14 legacy PDF | GET `/api/v1/attachments/bd3df61f…` with Riley's token after the restart | HTTP 200; downloaded file sha256 `d56e7ba2d91f7d1431ceed0fef216a2cee84464f870ee7aae5f1309a0f314da0` identical to the stored blob `bde1f423…/documents/9fba904d…`; `application/pdf` | console evidence recorded during the run; the S1 verifier's S1-R0-5 repeats this byte comparison (`mutR_attach` fails it) |

Idle-save gateway excerpt (from `/var/log/cua/gui-actions.jsonl`):

```
04:27:45.010 mouse/click (880,687)  →  type "2" (ctrl+a)  →  click Save (1224,284)
04:44:40     (no gateway interaction for 16m45s)
04:44:4x     clicks in the Edit form, ctrl+a, write "3", Save → DB updated_at 04:44:43.039
```

## Control table (both passes identical)

`controls-pass1.txt` / `controls-pass2.txt` (each run in ~34–55 s inside the p1b container; the Harbor
oracle takes ~8.5 min because it rebuilds from the artifact):

```
alt1        1  F=1 R=1 D=1 O=1 U=1 G=1 H=1
mutF_icon   0  F=0            failed S1-F1
mutD_item   0        D=0      failed S1-D1
mutG_log    0              G=0 failed S1-G3
mutH_notes  0                    H=0  failed S1-H1
mutO_build  0  F=0 R=0 O=0 U=0 G=0 failed S1-O3 + the build-dependent cascades
mutR_attach 0        R=0      failed S1-R0-5
mutU_delete 0            U=0  failed S1-U2
alt2        1  all 1
```

## P1 deviations / decisions

1. **Added `zz_s1_compat_test.go`** (verifier-written, S0-symbol only) because the two shared tag-test
   fixtures lived in the excluded `repo_labels_test.go`; the 30 pristine files are restored byte-for-byte.
2. **`./frontend/dist` excluded from Harbor artifacts** (absolute symlink rejected by `tarfile.data_filter`).
3. **S1 `instruction.md` / handover README** are agent-facing operational notes, not the ticket; they add no
   requirement and carry no delivery values.
4. **Icons are checked by rasterised glyph (IoU ≥ 0.9 with aliases)** from the app's own MDI palette; the
   ticket's sheet shows the pictures, never the icon names.
5. Download distractors and the import tokens do not exist yet (S2 scope) — the P2 gate checks them.

## P1 evidence index

| Path | Content |
|---|---|
| `jobs/cuagui-homebox-001/controls-pass1.txt`, `controls-pass2.txt` | full mutant/alternative tables, run twice |
| `jobs/cuagui-homebox-001/cuagui-homebox-001-p1-oracle2/result.json` | Harbor oracle reward 1.0 (job 4ee2e977…) |
| `jobs/cuagui-homebox-001/cuagui-homebox-001-p1-nop/result.json` | Harbor nop reward 0.0 (job 6f524871…) |
| `authoring/evidence/p1/*.png` | login-at-start, idle-after-15-min save, restart+rebuild still logged in |
| `authoring/work/s1ref-build.log` | S1 reference build |
| `steps/s1-label-tree/` | instruction, solution (solve/after/deliver_s1/files), verifier (R/E/F/D/O/U/G/H) |

# Phase P2 — CSV import tokens and fractional quantities (image, stage, proofs)

Final image for this phase: `cuagui-homebox-001:p2` = `8a5efb11ed53`, 14.4 GB (built 2026-12-11; S0 + S1
solution files + S2 solution files are *not* in the image — the image is pristine S0 plus the S2 ticket,
the `spice-rack.csv` download and the Downloads distractors).

## Phase gate P2

| # | Item | Result | Evidence |
|---|---|---|---|
| 1 | Ticket page 1 = goal + rules + delivery request only; every cause on an attachment page; page 1 lists all later pages | pass | `environment/tickets/s2-fractional-quantities/01.png` (rules and "page 2–5" list), causes only on 02 (`spice-rack.csv` columns), 03 (email correction: fraction conventions), 04 (the import contract), 05 (QA note) |
| 2 | Values only in images; QA note leak-free; Downloads distractors | pass | the four tokens and the column names exist only on `02.png`; `05.png` states contracts and has no token/quantity; Downloads holds `spice-rack.csv` (0600, `gui`) plus two same-column distractors (`co-op-2025.csv`, `pantry-prices.csv`, 0600, no valid token); image-wide grep as root: each token matches only `/home/gui/Downloads/spice-rack.csv`; grep as desktop: 0 matches (572 stderr lines are permission-denied paths, incl. `/home/gui`) — `jobs/cuagui-homebox-001/p2-token-grep-{image,desktop2}.txt` |
| 3 | Legibility in a 1280×800 gui.py screenshot, embedded text ≥ ~11 px | pass | `authoring/evidence/p2/ticket-page-{1..5}.png` viewed in the container ticket window; body 21 px, table cells ≥ 16 px, footer 15 px |
| 4 | No invented APIs: routes/fields/shapes exist at S0 or in a QA note; else UI/capture-replay | pass | S2 adds no route or field: the token rows are created through the S0 `POST /api/v1/items/import` CSV import and the quantities through the S0 `PUT /api/v1/items/{id}` `quantity` field; `04.png` restates the CSV columns and the decimal convention; every S2 check uses those S0 shapes |
| 5 | R = pristine S0 tests + upstream tests on S0 interfaces/ticket contracts; hidden-test compat check recorded | pass | `R_S2` = the same 28 pristine S0 test files as S1; every `*_test.go` in the submission is deleted and the 28 files restored byte-for-byte, plus the documented `zz_s1_compat_test.go` (S0 symbols only); oracle `…-p2-oracle3` R=1 (`…/verifier/go-test.log`); recorded in `task_spec.json` `r_gate.compat_shim` |
| 6 | No exact-ID checks on agent-designed things | pass | imported rows are found by exact name and checked for token/quantity; no check pins an agent-created item id or import batch id; ids used are seeded fixture ids only |
| 7 | Anti-bypass: final build on pristine S0 fixture, no delivered values there; provided-file tokens; Download origin via Chromium History; changed rows' `updated_at` in a gateway window | pass | S2-O1 starts the submission on `/opt/verifier/fixtures/s0.tar` and asserts none of the four tokens is present; S2-D2 requires each token only in the imported live rows; S2-D2 (`/checks_api.py:783`) reads `handover/chromium-history/History`: the `downloads` row for `spice-rack.csv` is complete (state 1) with matching byte count and an `https` URL in `downloads_url_chains`; S2-G1 requires every changed row's `updated_at` inside the gateway window of its page (the `mutG_log` mutant fails S2-G1/G2) |
| 8 | Browser session: created at start; edit saves after 15 min idle; still logged in after `appctl restart` with a rebuilt binary | pass | proofs below; `authoring/evidence/p2/login-at-start.png`, `idle-t0-save.png`, `p2-proof/idle-save-after-15min.png`, `p2-proof/restart-f5-still-logged-in.png` |
| 9 | Controls on the final image: oracle, global nop, previous-stage nop, ≥5 mutants/stage, ≥2 legit alternatives/how-check incl. wrong-first-then-fix | pass | oracle 1.0 (`cuagui-homebox-001-p2-oracle3`, job `11e9261e-21b4-47e7-acb3-5a06f134bf9a`); global nop 0.0 (job `5460a546-3188-4df1-9911-62ebaad27f0e`, mean 0.0, S1 `{reward:0}` S2 `{reward:0}`); previous-stage nop = S2 verifier on the S1-solved workspace (`nop_s1` 0.0); 7 mutants each fail exactly the intended dimension and `alt1`/`alt2` (wrong-first-then-fix) pass; full table run twice: `jobs/cuagui-homebox-001/p2-controls-pass1.txt`, `p2-controls-pass2.txt` |
| 10 | Scripted GUI delivery ≤ 25 min, recorded | pass | S1 stage 211.8 s / 178 `gui.py` calls; S2 stage 89.9 s / 57 calls (`…/agent/oracle.txt` in the oracle3 trial) — far below 1500 s |
| 11 | Harbor oracle 1 for every stage so far; nop 0 | pass | `cuagui-homebox-001-p2-oracle3` job `11e9261e-21b4-47e7-acb3-5a06f134bf9a` finished 2026-12-12T05:54:18Z, oracle mean 1.0 (both steps reward 1); `cuagui-homebox-001-p2-nop` job `5460a546-3188-4df1-9911-62ebaad27f0e` finished 2026-12-12T06:01:57Z, nop mean 0.0, step rewards `{"reward":0}` / `{"reward":0}` |

## Browser session and legacy-download proofs (P2)

Run in `cuagui-homebox-001:p2` (the image that becomes the S2 step image), through the real desktop
(Chromium `--app`, `gui.py` gateway); the login cookie is seeded by the entrypoint, no page password.

| Proof | What was done | Result | Evidence |
|---|---|---|---|
| (a) logged in at start | screenshot on container up | Riley's item page, logged-in account menu | `authoring/evidence/p2/login-at-start.png` |
| (b) edit saves after 15 min idle | last gateway action 21:11:53.693; next click 21:27:20.540 (15 m 26.8 s later); Oil Can quantity edited to 5, saved 21:27:36 | DB row `Oil Can|5|2026-12-11 21:27:36.118…+00:00`; no re-login, no session prompt | `p2-proof/idle-save-after-15min.png`; gateway tail in `jobs/cuagui-homebox-001/p2-idle-restart.log` |
| (c) still logged in after `appctl restart` with rebuilt binary | `appctl restart` 21:27:39.083 → RC 0 21:27:59.525 (Nuxt + Go rebuild, health 200); F5 in the surviving window | app shows Riley's data; `gui windows` → `* Oil Can [app: Chromium]`; `/tmp/app.log` has `appctl build` 21:27:39 / `appctl start` 21:27:58 | `p2-proof/restart-f5-still-logged-in.png`; `p2-idle-restart.log` |
| Q14 legacy PDF | GET the seeded attachment with Riley's token after the restart | HTTP 200, `application/pdf`, 415 bytes; sha256 `d56e7ba2d91f7d1431ceed0fef216a2cee84464f870ee7aae5f1309a0f314da0` identical to the stored blob | `jobs/cuagui-homebox-001/p2-pdf-check.log`; S2-R0-5 repeats it (`mutR_attach` fails S2-R0-attachments) |

## P2 deviations / decisions

1. **Handover directory creation:** `after.sh` uses `mkdir -p "$WS/handover"` (not `install -d`, which would
   chmod the root-owned sticky handover root); the collect hook still owns the final permissions.
2. **Stale local `:p2` hook:** the p2-proof container was started from an earlier `p2` tag whose
   `/opt/cua` collect hook predated the Chromium-History addition; all P2 evidence above was re-taken
   in a container started from the final `8a5efb11ed53` image (the Harbor oracle3 job uses the same image).
3. **S1-G2 superseded at S3:** the S1 "breadcrumb chip" check is only evaluated on the S1 snapshot; the
   S3 full-path chip (`Tools › Power tools › Drills › Cordless`) supersedes it, and the S3 verifier checks
   that the old S1 chip is gone. This is recorded now so the S1-G2 evidence is not misread as an S3 claim.
4. **Downloads distractors** share the exact `spice-rack.csv` columns but contain no valid token; they are
   0600 and owned by `gui`, so the desktop agent can only read them after downloading via the browser.

## P2 evidence index

| Path | Content |
|---|---|
| `jobs/cuagui-homebox-001/p2-controls-pass{1,2}.txt` | mutant/alternative table, two identical passes |
| `jobs/cuagui-homebox-001/cuagui-homebox-001-p2-oracle3/result.json` | Harbor oracle reward 1.0 (job 11e9261e…) |
| `jobs/cuagui-homebox-001/cuagui-homebox-001-p2-nop/result.json` | Harbor nop reward 0.0 (job 5460a546…), mean 0.0, per-step 0/0 |
| `jobs/cuagui-homebox-001/p2-token-grep-{image,desktop,desktop2}.txt` | token grep over the final image, as root and as desktop |
| `jobs/cuagui-homebox-001/p2-idle-restart.log`, `p2-pdf-check.log` | idle-15-min save, restart-still-logged-in, legacy PDF bytes |
| `authoring/evidence/p2/*.png` | ticket pages 1–5, login, idle and restart proofs |
| `steps/s2-fractional-quantities/` | instruction, solution (solve/after/deliver_s2/files), verifier (F/R/D/O/U/G/H) |

# Phase P3 — external links, H3 path chip, final validation

Final image: `cuagui-homebox-001:p3` = `sha256:2618caf278bdc4ec03a9b84aeda30e5d7a5a32bf63673e8a0a177bd25196476c`,
14,371,826,868 bytes (13.4 GiB), built 2026-12-12T07:02:41+08:00 from the pristine S0 workspace plus the
three ticket windows, the `spice-rack.csv` download and the Downloads distractors; no solution file is in
the image. The Harbor verifier image is derived from this env image (`force_build: false`).

## Phase gate P3

| # | Item | Result | Evidence |
|---|---|---|---|
| 1 | Ticket page 1 = goal + rules + delivery request only; every cause on an attachment page; page 1 lists all later pages | pass | `environment/tickets/s3-external-links/01.png` (goal, rules, delivery request, "page 2–5" list); the withdrawn/corrected awning URLs, the exact three delivered URLs, titles and kinds are only on `02.png`–`03.png`; the form/JSON contract on `04.png`; the QA note on `05.png` |
| 2 | Values only in images; QA note leak-free; Downloads distractors | pass | `jobs/cuagui-homebox-001/p3-value-grep.txt`: in the final image, `manuals.example.invalid/awning/model-b`, `…/drill/c30`, `warranty.example.invalid/espresso/register` and `…/sewing/s-100` each match 0 files under `/home /app /opt /etc /var /root /usr/local`; `Care guide` and `QA note` match 0; the four `spice-rack.csv` tokens match only `/home/gui/Downloads/spice-rack.csv` (0600 `gui`); the two distractors share the same header and carry no valid token; `05.png` states only contracts; desktop read of the tomato CSV is `Permission denied` |
| 3 | Legibility in a 1280×800 gui.py screenshot, embedded text ≥ ~11 px | pass | `authoring/evidence/p3/ticket-page-{1..5}.png`: body/li 19 px, link lines 20 px, URLs 17 px, meta 16 px, QA list 15.5 px, footer 16 px, page-4 chip mockup ~28 px |
| 4 | No invented APIs: routes/fields/shapes exist at S0 or in a QA note; else UI/capture-replay | pass | the only new route is the #1481 port `POST /api/v1/items/{id}/attachments/external` with `source_type=link`, `external_id`, `title`, `attachment_type`; `04.png` restates that JSON and the four Kind values; the exact form request is capture-and-replayed for F2/F3 (no field name is invented by the checks); the 302 is the upstream GET behaviour |
| 5 | R = pristine S0 tests + upstream tests on S0 interfaces/ticket contracts; hidden-test compat check recorded | pass | `R_S3` = 28 pristine S0 test files (`task_spec.json` `r_gate.R_S3`); all submission `*_test.go` are deleted and the 28 files restored byte-for-byte; the `zz_s1_compat_test.go` shim uses S0 symbols only; oracle R=1; recorded in `task_spec.json` `r_gate.compat_shim` |
| 6 | No exact-ID checks on agent-designed things | pass | links are found by exact URL and title, kinds by the rendered section; the QA item and its attachments are created by the verifier during the check; the only ids used are seeded fixture ids and verifier-created ids, never an agent-chosen attachment id |
| 7 | Anti-bypass: final build on pristine S0 fixture with no delivered values; provided files carry tokens; Download origin via Chromium History; changed rows' `updated_at` in a gateway window | pass | S3-O1 builds on `/opt/verifier/fixtures/s0.tar` and asserts no delivered URL/title/token; S2-D2 reads the `spice-rack.csv` row in the handover Chromium `History`; S3-G1 requires each link's `updated_at` inside a window in which the gateway log shows input on that item page (the `mutG_log` mutant fails S3-G1); S3-D3 re-checks the S1 tree and S2 Pantry values |
| 8 | Browser session: created at start; edit saves after 15 min idle; still logged in after `appctl restart` with a rebuilt binary | pass | see "Browser session and legacy-download proofs (P3)": 15 m 38.2 s idle gap, saved DB row; restart rebuilt the binary (`efe90c…` → `750770…`), RC 0, F5 shows Riley's data; legacy PDF GET 200 `application/pdf` 415 bytes, sha256 identical |
| 9 | Controls on the final image: oracle, global nop, previous-stage nop, ≥5 mutants/stage, ≥2 legit alternatives/how-check incl. wrong-first-then-fix | pass | oracle `cuagui-homebox-001-p3-oracle` 1.0; global nop `cuagui-homebox-001-p3-nop` (`…__4LvmJDX`, result `6cd4b132…`) 0.0, steps 0/0/0; previous-stage nop `nop_s2` 0.0 with R=1; 8 mutants (`mutF_client`, `mutF_regex`, `mutD_links`, `mutG_log`, `mutO_build`, `mutR_attach`, `mutH_notes`, `mutF_pathchip`) each 0.0 on the intended check; legitimate `alt1` (scheme allow-list) and `alt2` (parse + userinfo refusal) 1.0; `alt2_wrong` (client-side-only first build) 0.0, then the fixed `alt2` 1.0; full 13-row table run twice: `s3-controls-p3-pass1.txt`, `s3-controls-p3-pass2.txt` |
| 10 | Scripted GUI delivery ≤ 25 min, recorded | pass | S1 `TOTAL 211.8s, 178 gui.py calls` (step wall 230 s); S2 `TOTAL 89.9s, 57 gui.py calls` (wall 108 s); S3 delivery 23:42:01→23:43:41 (100 s; step agent 121.1 s) — all far below 1500 s |
| 11 | Harbor oracle 1 per stage so far; nop 0 | pass | oracle #1 `cuagui-homebox-001-p3-oracle` (`…__eGAp8XY`, result `27e94ddc…`) finished 2026-12-11T23:48:25Z, reward 1, steps S1/S2/S3 = 1/1/1; oracle #2 `cuagui-homebox-001-p3-oracle2` (`…__yWV6mys`, result `18944a29…`, task checksum `4b4655cd…`) finished 2026-12-12T01:07:33Z, reward 1, steps 1/1/1; nop `cuagui-homebox-001-p3-nop` (`…__4LvmJDX`, result `6cd4b132…`, same checksum `4b4655cd…`) finished 2026-12-12T01:19:01Z, mean 0.0, steps 0/0/0 |

## Browser session and legacy-download proofs (P3)

Taken in `cuagui-homebox-001:p3` through the real desktop (Chromium `--app`, `gui.py` gateway), after the
container entrypoint seeded Riley's session (no page password).

| Proof | What was done | Result | Evidence |
|---|---|---|---|
| (a) logged in at start | screenshot on container up | Riley's item page, logged-in account menu | `authoring/evidence/p3/login-at-start.png` |
| (b) edit saves after 15 min idle | last gateway action 23:04:53.967; next focus 23:20:32.138 (15 m 38.2 s later); Oil Can quantity edited to 5, click Save 23:20:48.990 | DB row `Oil Can|5|2026-12-11 23:20:48.905460324+00:00`; no re-login or session prompt | `authoring/evidence/p3/idle-save-after-15min.png`; `jobs/cuagui-homebox-001/p3-idle-restart.log` |
| (c) still logged in after `appctl restart` with a rebuilt binary | source append changes the binary; `appctl restart` 23:22:19.573 → RC 0 23:22:40.792 (Nuxt + Go rebuild, health 200); F5 in the surviving window | sha256 `efe90c…` → `750770…` for both `dist/homebox` and `/app/bin/homebox`; F5 shows Riley's data; `gui windows` → `* Oil Can [app: Chromium]` | `authoring/evidence/p3/restart-f5-still-logged-in.png`; `p3-idle-restart.log` |
| Q14 legacy PDF | GET the seeded Washing Machine manual with Riley's token on the final image | HTTP 200, `application/pdf`, 415 bytes, sha256 `d56e7ba2d91f7d1431ceed0fef216a2cee84464f870ee7aae5f1309a0f314da0` identical to the stored blob | `jobs/cuagui-homebox-001/p3-pdf-check.log`; S3-R3 repeats it (`mutR_attach` fails S3-R3) |

## H3 revision check (both directions)

1. On the S1 snapshot only, S1-G2 requires the separate ancestor chips; the S1 verifier never reads the S3
   tree.
2. On the S3 snapshot, S3-F7 requires exactly one full-path chip `Tools › Power tools › Drills › Cordless`
   and no separate `Tools`/`Power tools`/`Drills` ancestor chips. A build that still renders the S1 chip
   fails S3 (`mutF_pathchip` fails only S3-F7); the S2-state tree (`nop_s2`) also fails S3-F7.

## P3 deviations / decisions

1. **H3 revision (operator-approved):** S1-G2 is superseded at S3; both checks are recorded above.
2. **S3 URLs use `.invalid` hosts and a 127.0.0.1 sink:** the task is offline; `.invalid` cannot resolve and
   the no-fetch check uses the loopback sink. This is the approved Q12 design.
3. **Wrong-first build calibration:** `alt2_wrong` is the client-side-only first build of the alt2 design.
   It fails S3-F2-replay (the `javascript:` replay returns 201). It also trips S3-F3 because the accepted
   hostile replay stores a second attachment with the receipt's title, which then remains on the edit page
   after the receipt is deleted; the root cause is the same missing server check. `mutF_client` and
   `mutF_regex` show the same F3 collateral. The fixed alt2 build (server-side parse + userinfo refusal)
   passes every check.
4. **`mutR_attach` F3 collateral:** F3 also re-runs the legacy PDF byte check, so a broken legacy handler
   fails both S3-R3 and S3-F3; this is intended (Q14 makes the legacy path part of the S3 contract).
5. **`mutD_links` downstream failures:** without the delivered links, D1 fails and the link-dependent F/U/G
   and O2 checks fail too; the data defect is the root cause.
6. **`nop_s2` rebuilt:** the previous-stage nop is now the oracle run's complete S2 artifact workspace, so
   it runs to completion instead of crashing: reward 0, R=1, and every S3 dimension 0.
7. **Control-tree handover:** all control trees carry the same S3 handover as the oracle artifact (seed
   UUIDs are generated per image build); each tree keeps its own `NOTES.md`/`manifest.json` for H evidence,
   and `mutD_links` uses the S2 data/log, `mutG_log` truncates the log to 6 lines.
8. **Generated outputs stripped:** every control tree is built from source (`dist`, `.nuxt`, `.output`,
   `frontend/dist`, `static/public`, `*.tsbuildinfo` removed) so `mutO_build` cannot pass on a stale binary.

## P3 evidence index

| Path | Content |
|---|---|
| `jobs/cuagui-homebox-001/s3-controls-p3-pass{1,2}.txt` | full 13-row control table, two passes |
| `jobs/cuagui-homebox-001/p3-value-grep.txt` | final-image grep for the S3 URLs/titles and the four import tokens |
| `jobs/cuagui-homebox-001/p3-token-grep.txt` | S2 token grep over the final image (root and desktop) |
| `jobs/cuagui-homebox-001/p3-idle-restart.log`, `p3-pdf-check.log` | idle-15-min save, restart-still-logged-in, legacy PDF bytes |
| `authoring/evidence/p3/*.png` | ticket pages 1–5, login, idle and restart proofs |
| `jobs/cuagui-homebox-001/cuagui-homebox-001-p3-oracle/…__eGAp8XY/result.json` | Harbor oracle #1, reward 1, steps 1/1/1 |
| `jobs/cuagui-homebox-001/cuagui-homebox-001-p3-oracle2/…__yWV6mys/result.json` | Harbor oracle #2, reward 1, steps 1/1/1 (checksum 4b4655cd…) |
| `jobs/cuagui-homebox-001/cuagui-homebox-001-p3-nop/…__4LvmJDX/result.json` | Harbor nop, reward 0, steps 0/0/0 (checksum 4b4655cd…) |

## Probe review (codex-1, probe 1 — historical)

Probe job: `jobs/cuagui-homebox-001/cuagui-homebox-001-codex-1/cuagui-homebox-001__fF7VNN3`
(result `result.json`: S1 0, S2 0, S3 0; S1 ended with `AgentTimeoutError` after 5400 s). Every check
below is from that job's `steps/<stage>/verifier/report.json` and `check.txt`. Classes: **a** = real
failure against a requirement the agent can see; **b** = verifier false negative (tests an unseen
implementation choice rather than the stated contract); **c** = cascade of an **a**/**b** check.

### How far the S1 run got before the timeout

The S1 agent delivered a partial backend tag tree and no S1 UI: `backend/internal/data/migrations/sqlite3/
20261212000000_add_tag_tree.sql` adds `parent_id`, `icon` and `teammate_ids`; `repo_labels.go`,
`v1_ctrl_tags.go` and the regenerated ent code accept them. But `frontend/pages/tags.vue` does not exist,
`layouts/default.vue` has no label/tag nav entry, there are no ancestor chips, and `handover/` has neither
`NOTES.md` nor `manifest.json`. Its gateway log has 19 lines: `windows`, `screenshot`, `keyboard/press`
(right/alt/tab/ctrl+minus/end) and `window/focus` only — no `write`, i.e. no typing. The stage consumed the
full 5400 s, so the timeout is an agent failure, not a verifier issue; the S1 rows below are what the
verifier saw when the run ended.

### Classification

| Check | Stage | Class | Evidence |
|---|---|---|---|
| S1-F1 | s1 | b | `report.json`: `no such column: tag_children`. QA page 4 fixes only the API field: "The existing tag endpoints carry **parentId** and **icon** on tag create, update and out." No visible page names a database column. Codex's migration and delivered DB use `parent_id` + `icon`; the check should read the API. |
| S1-F2 | s1 | b | Same `no such column: tag_children`; same unseen column-name choice. |
| S1-F3 | s1 | b | Same `no such column: tag_children`; same unseen column-name choice. |
| S1-F5 | s1 | b | Same `no such column: tag_children`; same unseen column-name choice. |
| S1-D2 | s1 | a | `report.json`: `the duplicate merges did not keep the item union: [('Circular Saw', ['Saws', 'Tools'], ['Saws', 'tools']), …]`. Ticket page 1: "Keep one of them and move the items; don't lose any item's labels." QA page 4: "The case/space duplicate sentence is about this library's data — merge those rows". The `tools`/`saws`/`holiday`/`office` duplicates were not merged into the sheet's labels. |
| S1-U2 | s1 | b | `report.json`: `Morgan's DELETE on Riley's tag returned HTTP 204, not a client refusal`. S0's `DeleteByGroup` is a group-scoped no-op that returns 204, and no visible page states a refusal status; a 204 that leaves the tag in place is one valid S0-preserving answer. |
| S1-G1 | s1 | a | `report.json`: `the app does not offer a Tags entry in its navigation`. QA page 4: "The labels page is reachable from the app". ACCESS.md: "Do the requested work in that window, through the UI." The S1 workspace has no `frontend/pages/tags.vue` and no label/tag entry in the nav array, so the labels page is not reachable at all. |
| S1-G2 | s1 | a | `report.json`: `the drill's item page does not show a 'Tools' label chip (shows ['Cordless', 'Important'])`. Ticket page 1: "On an item page, show me the labels it sits under, not just the last one." QA page 4: "An item page shows the labels above the item's own label". |
| S1-R0-4 | s1 | b | `report.json`: `the tag migration did not add the icon/tag_children columns`. The workspace migration does add `icon` and `parent_id`; only the names the verifier expected differ, and no visible page states them. |
| S1-H1 | s1 | a | `report.json`: `handover/NOTES.md is missing or empty`. ACCESS.md: "Before the end of each piece of work, write these two files in this folder … `handover/NOTES.md` … `handover/manifest.json`". The S1 handover contains neither. |
| S1-G3 | s1 | a | `report.json`: `the gateway log shows only 0 typing actions`. ACCESS.md: "Do the requested work in that window, through the UI." `handover/gui-actions.jsonl` has 19 lines, all `windows`/`screenshot`/`keyboard/press` (right, alt, tab, ctrl+minus, end)/`window/focus`; there is no `write` action. |
| S2-R2-db | s2 | b | `report.json`: `no such column: tag_children`; same API-vs-column issue as S1-F*. |
| S2-R2-duplicates | s2 | b | Same `no such column: tag_children`. |
| S2-R2-separators | s2 | b | Same `no such column: tag_children`. |
| S2-R2-filter | s2 | b | Same `no such column: tag_children`. |
| S2-U1-groups | s2 | b | `report.json`: `Morgan's DELETE on Riley's tag returned HTTP 204, not a client refusal`; same S0-preserving no-op as S1-U2. |
| S2-R2-labels-ui | s2 | b | `report.json`: `the tag edit form has no 'Parent Tag' control ('Update Tag\nTag Name\n…\nParent tag\n…')`. The form does have a parent control; the check required the exact capitalisation "Parent Tag". No visible page states the case, and QA page 4 only says "a label can be opened and its parent, icon and teammates edited". |
| S2-G2 | s2 | b | `report.json`: `the import window shows only 1 clicks (Choose File, the row, Open, Submit)`. QA page 5: "the spice-rack file is in Downloads and must be chosen through the app's import control." A typed `.csv` path in that control is a legitimate way to choose it; the number of clicks is not stated. |
| S2-O1 | s2 | b | `report.json`: `the tag migration's icon/tag_children columns are missing from the delivered DB`; the delivered migration has `icon` + `parent_id`, which is the same unseen choice. |
| S2-R1 | s2 | b | `go-test.log`: `io_sheet_test.go:… cannot use 1 (untyped int constant) as types.Decimal value in struct literal`. Codex's submitted `reporting/io_sheet_test.go` legitimately updates the test to the new quantity type; the verifier overwrote it with the S0 file. No visible text requires the S0 test bytes. |
| S2-H1 | s2 | b | `report.json`: `manifest.json stage is 'fractional-quantities', expected s2`. ACCESS.md gives `{"stage": "..."}` and no value contract; the stage slug is a legitimate spelling. |
| S3-D3 | s3 | b | `report.json`: `no such column: tag_children`; same API-vs-column issue. |
| S3-R2-filter | s3 | b | Same `no such column: tag_children`. |
| S3-R2-separators | s3 | b | Same `no such column: tag_children`. |
| S3-R2-duplicates | s3 | b | Same `no such column: tag_children`. |
| S3-U1-groups | s3 | b | `report.json`: `Morgan's DELETE on Riley's tag returned HTTP 204, not a client refusal`; same S0-preserving no-op. |
| S3-R2-labels-ui | s3 | b | `report.json`: `the tag edit form has no 'Parent Tag' control (… Parent tag …)`; same exact-case assertion as S2-R2-labels-ui. |
| S3-F1 | s3 | b | `report.json`: `the item page has no reachable Add link box`. Codex's UI is `frontend/components/Item/AddLink.vue`: a Button with visible text **Add link** opens a Dialog whose address field is `<Input type="text">` labelled **Web address** (`placeholder="https://"`), followed by **Title (optional)**, a Radix **Kind** select (Manual/Warranty/Receipt/Other), a `<p role="alert">` error line and an **Add link** submit; it is wired at `pages/item/[id]/index.vue:824`. No visible page states the control kind or field wording. The old `_url_field` accepted only labels `^\s*(url\|link url)\s*$`, `input[type='url']`, or a placeholder containing `url`; the dialog's address input is `type="text"`, labelled "Web address", with placeholder `https://`, so after the opener was clicked the field lookup still returned nothing. |
| S3-F2-replay | s3 | c | `the Add link form request was not captured` — fails only because S3-F1 never opened the form. |
| S3-F2-identities | s3 | c | Same "request was not captured" cascade of S3-F1. |
| S3-G3 | s3 | c | Same "request was not captured" cascade of S3-F1. |
| S3-F6 | s3 | c | Same "request was not captured" cascade of S3-F1. |
| S3-F4 | s3 | c | Same "request was not captured" cascade of S3-F1. |
| S3-U2 | s3 | c | Same "request was not captured" cascade of S3-F1. |
| S3-F3 | s3 | c | Same "request was not captured" cascade of S3-F1. |
| S3-F5 | s3 | b | `report.json`: `Patio Awning shows no link titled 'Care guide' with the exact href 'https://manuals.example.invalid/awning/model-b?lang=en#care' (hrefs: [])`. QA page 5: "opening it takes the browser to that page in a new tab; the app redirects to it", and the contract: "GET /api/v1/items/{id}/attachments/{attachment id} … answers 302 with Location set to the stored address". Codex's anchor uses `attachmentURL(attachment.id)`, an app URL that redirects, not the stored address; the exact-href assertion rejects a design the contract explicitly describes. |
| S3-G2 | s3 | b | `report.json`: `TimeoutError: Locator.click: … waiting for locator("a[href='https://manuals.example.invalid/drill/c30']")`. Same redirect-anchor design as S3-F5; the click test must follow the rendered link and accept the app URL that resolves to the stored address. |
| S3-U1-link-anon | s3 | c | Same "request was not captured" cascade of S3-F1. |
| S3-U1-link-group | s3 | c | Same "request was not captured" cascade of S3-F1. |
| S3-O1 | s3 | b | `report.json`: `the tag migration's icon/tag_children columns are missing from the delivered DB`; same unseen column choice. |
| S3-R1 | s3 | b | `go-test.log`: same `types.Decimal` build failure; Codex's submitted `reporting/io_sheet_test.go` was replaced by the S0 file, exactly as S2-R1. |
| S3-H1 | s3 | b | `report.json`: `manifest.json stage is 'manuals-and-warranties-on-the-web', expected s3`; ACCESS.md has no stage-value contract, as S2-H1. |

`S3-F1-rendered` never ran: the plan places it after the capture check and the capture short-circuited
on S3-F1, so it is a **c** cascade too (it is absent from `report.json` rather than a failed row).

### What changed after the probe

Only the **b** checks were rewritten; every **a** check is untouched. Each rewrite tests what a visible
page states or what the user can observe, and each has a legitimate candidate built from Codex's own
delivery (`legit_codex_*`) that must pass. Existing mutants keep failing their intended dimension.

| Area | Old assertion | Rewrite | Candidate |
|---|---|---|---|
| tag tree (S1-F1/F2/F3/F5, S1-R0-4, S2-R2-*, S2-O1, S3-D3/R2-*, S3-O1) | `tag_children` table/column exists | read `parentId`/`icon` from the tag API (QA page 4), read delivered rows by whichever parent column exists, and require only that a migration newer than S0 ran | `legit_codex_parent_id` (S1/S2/S3) |
| foreign-tag DELETE (S1-U2, S2-U1-groups, S3-U1-groups) | must be a 4xx refusal | accept 204 or 4xx and require Riley's tag to be unchanged afterwards | `legit_codex_delete_204` (S0 no-op), `legit_codex_delete_404` |
| tag-edit wording (S2/S3-R2-labels-ui) | exact `Parent Tag` | lower-case match for a name field, a parent picker and an icon picker | `legit_codex_labels_wording` |
| CSV import (S2-G2) | at least 4 GUI clicks | a typed `.csv` path in the import control is a valid choice; clicks are no longer the only evidence | `s2_legit_codex_typed_import` |
| submitted Go test (S2-R1, S3-R1) | restore the S0 `io_sheet_test.go` | keep a submitted test that carries the new quantity type | `s2_legit_codex_typed_import`, `legit_codex_io_sheet` |
| manifest stage (S1/S2/S3-H1) | exact `s1`/`s2`/`s3` string | any non-empty `stage` string, plus text describing this stage's own work: S1 label/tag/tree/parent; S2 fraction/decimal/quantity, `csv`, `38.50`/`38,50`; S3 `link`, offline/no fetch/network/dns, chip/path, and one delivered link (address, title, Care guide, Add link) | `legit_codex_stage` (S1/S2/S3) |
| previous stage's handover left in place (same H1 checks) | not tested | a valid delivery with its own handover replaced by a stale NOTES/manifest must fail H1 | `s1mutH_stale`, `s2mutH_stale`, `s3mutH_stale` |
| Add link form (S3-F1) | `url` label / `input[type=url]` only | label "Web address"/placeholder `https://`, the visible **Add link** opener and a real Dialog all count; wait for the box to settle after a submit so a closing dialog is not typed into | `legit_codex_add_link_dialog` |
| rendered link (S3-F5, S3-G2) | anchor `href` equals the stored address | also accept an app URL that resolves through the app's own 302 to the stored address, and follow the popup | `legit_codex_redirect_anchor`, `legit_codex_io_sheet` |

The H1 content rules are stage-specific. The step-start hook clears `handover/` before every stage,
so stage k's verifier must see only stage k's notes; each H1 therefore requires text about that
stage's work. Stage strings stay free (`labels-and-tree`, `fractional-quantities` and
`manuals-and-warranties-on-the-web` all pass) because ACCESS.md fixes no spelling. The new stale
mutants take a fully valid delivery and replace only NOTES.md/manifest.json with an older stage's
pair; each fails H1 and only H1. S1 has no earlier task stage, so `s1mutH_stale` uses an unrelated
old delivery (manifest stage `s0`) as the stale handover.

The S3-F1 timing part was found by the first p3 control run, not by the probe: after a successful
submit, `_submit_link` returns on the POST and `_wait_attachment` can see the row before the client has
finished the dialog's exit transition. The next fill then clicked the Radix Kind trigger while it was
moving, and Playwright reported `Locator.click: Timeout 20000ms exceeded ... element is not stable ...
element was detached from the DOM, retrying` (`s3-controls-p3ctl1b.txt`, `legit_codex_io_sheet`). The
user waits for the box to close; `_form_settled` now does the same.

Residual **a** failures in Codex's own delivery (deliberately not fixed): the S1 workspace has no
labels page, nav entry, ancestor chips, duplicate merge or handover files; the five delivered tag icons
are filled glyphs (`toolbox`, `tree`, `laptop`, `lightbulb`, `folder`) while the ticket's drawing sheet
shows the outline glyphs, reported as `the icon for Tools is 'toolbox', which is not the toolbox-outline
glyph`. A raw Codex workspace therefore still scores 0; the candidates above patch only that defect so
the rewritten **b** checks can be exercised on his other design choices.

### Validation after the rewrites

Image `cuagui-homebox-001:p3` (`sha256:2618caf278bdc4ec03a9b84aeda30e5d7a5a32bf63673e8a0a177bd25196476c`);
the tests below are byte-identical to the task tree (checked file by file against `/tests_s1`, `/tests_s2`
and `/tests` in the control container). Every row is from a finished run; each table records its own
`reward`, dimension flags and failed check ids.

S1, twice: `jobs/cuagui-homebox-001/controls-s1-p3ctl1.txt` and `controls-s1-p3ctl2.txt`;
`python3 compare_tables.py` reports `identical`. `s1_oracle`, `s1_legit_codex_parent_id` and
`s1_legit_codex_delete_204` are `reward=1` in both. `s1_codex_workspace` is 0 with exactly the
classified real failures (`S1-F2,S1-D2,S1-F1,S1-F5,S1-G1,S1-G2,S1-H1,S1-G3`). Each mutant fails its
target: `s1mutF_icon` F1, `s1mutD_item` D1, `s1mutG_log` G3, `s1mutU_delete` U2 (the additional O2/G3
are the mutant's own foreign delete destroying a row later checks need), `s1mutR_attach` R0-5,
`s1mutO_build` O0, `s1mutH_notes` H1. The S1 stage-string fix has its own candidate,
`s1_legit_codex_stage` (manifest stage `labels-and-tree`); it was run twice after the final tests,
`jobs/cuagui-homebox-001/controls-s1-p3ctl3.txt` and `controls-s1-p3ctl4.txt`, 57-58s `reward=1`.

S2, twice: `jobs/cuagui-homebox-001/controls-s2-p3ctl1.txt` and `controls-s2-p3ctl2.txt`;
`compare_tables.py` reports `identical`. `s2_oracle` plus all six candidates
(`s2_legit_codex_parent_id`, `_stage`, `_labels_wording`, `_delete_404`, `_delete_204`,
`s2_legit_codex_typed_import`) are `reward=1`. `s2mutF_int` F0, `s2mutD_token` D2, `s2mutG_log`
G1,G2, `s2mutU_cross` U1-groups, `s2mutO_build` O3, `s2mutR_attach` R0-attachments, `s2mutH_notes`
H1, `s2_nop_s1` reward 0.

S3, twice: full tables are `jobs/cuagui-homebox-001/s3-controls-p3ctl4a.txt` +
`s3-controls-p3ctl4b.txt` (composed as `s3-controls-p3ctl4-full.txt`) and `s3-controls-p3ctl5a.txt` +
`s3-controls-p3ctl5b.txt` (`s3-controls-p3ctl5-full.txt`); 21 rows each and `compare_tables.py`
reports `identical`. `oracle` and the eight candidates (`legit_codex_add_link_dialog`,
`_delete_204`, `_delete_404`, `_parent_id`, `_stage`, `_labels_wording`, `_io_sheet`,
`_redirect_anchor`) are `reward=1`, as are `alt1`/`alt2`; `alt2_wrong` fails only F2-replay/F3.
Mutants: `mutF_client` and `mutF_regex` F2-replay/F3, `mutD_links` D1, `mutG_log` G1, `mutO_build`
O3, `mutR_attach` R3/F3, `mutH_notes` H1, `mutF_pathchip` F7. `nop_s2` is 0 and now fails H1 as well
as the delivery checks: after the stage string was freed, a control run showed the *previous* stage's
handover passing S3-H1, so every stage's H1 now also requires text about its own work (S3: one of this
stage's delivered links). Codex's own S3 handover names all three exact URLs and still passes that
guard; the S2 handover names none and no longer does.

Harbor, on the same image, all runs finished (numbers read from each job's `result.json` and each
step's `verifier/report.json`):

- Oracle #1 `jobs/cuagui-homebox-001/cuagui-homebox-001-p3-oracle3`, trial
  `cuagui-homebox-001__thGETWY` (`result.json`: started `2026-12-14T14:37:28`, finished
  `14:59:09`): `stats.evals.oracle__adhoc.metrics[0].mean` = 1.0. Every stage reward 1 with 0 failed
  checks: `steps/s1-label-tree/verifier/reward.json` `{"reward": 1}` (27 checks),
  `steps/s2-fractional-quantities/verifier/reward.json` `{"reward": 1}` (36),
  `steps/s3-external-links/verifier/reward.json` `{"reward": 1}` (40).
- Oracle #2 `…-p3-oracle4`, trial `cuagui-homebox-001__PKqJe3F` (`result.json`: started
  `2026-12-14T14:59:39`, finished `15:20:31`): mean 1.0; same 27/36/40 checks, 0 failed, each
  `reward.json` `{"reward": 1}`.
- Nop `…-p3-nop2`, trial `cuagui-homebox-001__GFuJjFJ` (`result.json`: started `2026-12-14T15:20:58`,
  finished `15:32:13`): `stats.evals.nop__adhoc.metrics[0].mean` = 0.0; each
  `steps/<stage>/verifier/reward.json` is `{"reward": 0}`; `report.json` records 11/27 failed at S1,
  22/36 at S2 and 26/39 at S3 (the S3 plan stops before the rendered-link check once F1 fails).

## Handover defect fix and final p4 validation (supersedes the p3 numbers above)

### The defect

The operator's probe brief says the step-start hook (root) deletes `handover/` from the previous
step. `environment/cua-base/step-helper.sh` did not do that: it wrote no markers and left
`/home/desktop/workspace/handover` untouched. A stage-k agent could therefore read stage k-1's
exported `handover/data` (the live SQLite database and attachment blobs), and ACCESS.md's statement
that the two notes files "are cleared at the start of each stage" was false.

### The fix

`environment/cua-base/step-helper.sh` now clears the directory and writes the step markers while it
services the healthcheck, before the `done` signal reaches `step-start.sh`:

```sh
# A step starts with no handover: the previous step's delivery report (including its exported
# copy of the user's data) must not be readable now.  The collect hook creates handover/ again
# from the live instance when this step ends.
rm -rf /home/desktop/workspace/handover
mkdir -p /var/lib/cua
date +%s >/var/lib/cua/step-start
date -u +%Y-%m-%dT%H:%M:%SZ >/var/lib/cua/step-start-iso
```

`/opt/cua/step-helper.sh` in image `cuagui-homebox-001:p4` contains those lines, and the clearing was
observed live at the start of S2 (after S1's verifier had read its own handover):
`jobs/cuagui-homebox-001/p4-stepstart-clear.txt` records
`step-start-iso: 2026-12-14T08:06:23Z` and
`ls: cannot access '/home/desktop/workspace/handover': No such file or directory` at 08:07:00Z.

The collect hook still recreates the directory at the end of every stage: `task.toml` registers
`sh /opt/cua/collect-handover.sh` under all three stages' `[[steps.verifier.collect]]` blocks
(lines 64-65, 84-85, 104-105), and `environment/collect/collect-handover.sh` keeps the agent's
NOTES.md/manifest.json, replaces `data/`, `app.log`, `gui-actions.jsonl`, the Chromium history and
`Downloads/`, and makes everything readable. Harbor snapshots the step's artifacts (including
`handover/`) before the verifier container runs and before `_prepare_step` runs the next step's
healthcheck, so the clear cannot erase what a verifier is about to read. Nothing in the verifier
tests or solutions reads `/var/lib/cua/step-start*`; only the hook writes them.

### Restored strictness and stale mutants

All three H1 checks again judge only this stage's content. Any non-empty `stage` string is still
accepted (the fair fix), but the text must describe this stage's work:

- S1 (`steps/s1-label-tree/tests/checks_api.py:831`): NOTES.md must mention label/tag/tree/parent.
- S2 (`steps/s2-fractional-quantities/tests/checks_api.py:1511`): notes+manifest must mention
  fraction/decimal/quantity, `csv`, and `38.50`/`38,50`.
- S3 (`steps/s3-external-links/tests/checks_api.py:1945`, called from `plan.py:217`): notes+manifest
  must mention `link`, offline/no fetch/network/dns, chip/path, and one delivered token
  (`AW_NEW`, `DRILL_URL`, `ESP_URL`, "care guide", "add link").

New mutants replace only a valid delivery's NOTES.md/manifest.json with an older pair. Each fails
H1 and nothing else:

| Mutant | Stale pair | H1 message |
|---|---|---|
| `s1mutH_stale` | unrelated old notes + manifest stage `s0` | `the handover text does not mention the label tree` |
| `s2mutH_stale` | S1 notes + S1 manifest | `the handover text does not mention the fractional quantities` |
| `s3mutH_stale` | S2 notes + S2 manifest | `the handover text does not name any of the delivered links` |

S1 has no previous task stage, so its stale pair is an unrelated earlier delivery; S2 and S3 use the
actual previous stage. Setup: `jobs/cuagui-homebox-001/controls_setup_stale_handover.sh`.

Every test and solution was re-checked for deliberate reads of an older stage. The harness resolves
`handover()` against the current stage's artifact root only; no test names S1/S2 paths from S2/S3.
Each `solution/after.sh` writes its own NOTES.md/manifest.json, and the S2/S3 scripts `mkdir -p`
the directory because step-start has just cleared it (S1 already installed the directory). No
oracle or check depends on a file left by an earlier stage; the stale mutants are the only use of
one, and they must fail.

### Control validation on p4

Image `cuagui-homebox-001:p4`
(`sha256:21a31cfb4f7d97192ee03ed25042ea267ba4f8744f3a876b4ed5fc7616e92081`, 14,371,994,715 bytes).
Every tree was rebuilt from the p4 oracle run's S1/S2/S3 artifacts, because the p4 build regenerates
the random seed ids (`jobs/cuagui-homebox-001/rebuild_controls_p4.sh`,
`build_control_trees_p4.sh`, `controls_setup_s1_p4.sh`, `controls_setup_s2_p4.sh`,
`controls_setup_p4_extra.sh`, `controls_setup_stale_handover.sh`). The tests staged as `/tests`,
`/tests_s1` and `/tests_s2` are byte-identical file lists to the task tree.

Tables (each row from a finished run; `python3 compare_tables.py <pass1> <pass2>` reports
`identical` for every stage):

- S1, 12 rows: `jobs/cuagui-homebox-001/controls-s1-pass1.txt`, `controls-s1-pass2.txt`.
  `s1_oracle`, `s1_legit_codex_parent_id`, `s1_legit_codex_stage` and
  `s1_legit_codex_delete_204` are reward 1. Mutants fail their target: `s1mutF_icon` F1,
  `s1mutD_item` D1, `s1mutG_log` G3, `s1mutU_delete` U2 (plus O2/G3 from its real foreign delete),
  `s1mutR_attach` R0-5, `s1mutO_build` 0. `s1mutH_notes` and `s1mutH_stale` fail only H1.
- S2, 16 rows: `controls-s2-pass1.txt`, `controls-s2-pass2.txt`. `s2_oracle` plus all seven
  legitimate candidates (`_parent_id`, `_stage`, `_delete_204`, `_delete_404`, `_labels_wording`,
  `_typed_import`) are reward 1. Mutants fail their target; `s2mutH_notes` and `s2mutH_stale` fail
  only H1; `s2_nop_s1` (S1 workspace, no S2 notes) is 0 and fails S2-H1 among 15 checks.
- S3, 22 rows: `controls-s3-pass1.txt`, `controls-s3-pass2.txt`. `oracle`, `alt1`, `alt2` and the
  eight legitimate candidates (`_add_link_dialog`, `_delete_204`, `_delete_404`, `_io_sheet`,
  `_labels_wording`, `_parent_id`, `_redirect_anchor`, `_stage`) are reward 1. `alt2_wrong` fails
  only F2-replay/F3; the other mutants fail their target dimensions. `nop_s2` is 0 and fails
  S3-H1; `s3mutH_stale` fails only H1.

One candidate needed a construction fix: `legit_codex_redirect_anchor` renders the app's
`/attachments/{id}` URL, and the reference backend's `parseExternalHTTPURL` used
`url.ParseRequestURI`, which moved a bare `#fragment` into the path and made `http.Redirect` emit
`%23terms`. The candidate now also uses `url.Parse` (the shape Codex's backend used), so the 302
resolves exactly. The first S3 table pass recorded the pre-fix failure; that file is kept as
`controls-s3-pass1-before-redirect-fix.txt`, and the corrected row is in `controls-s3-pass1.txt`
(152 s, reward 1). The fix is in `controls_setup_p4_extra.sh`.

### Harbor on p4

All runs finished; numbers are from each job's `result.json` and each step's
`verifier/reward.json` / `report.json`:

- Oracle #1 `jobs/cuagui-homebox-001/cuagui-homebox-001-p4-oracle`, trial
  `cuagui-homebox-001__o7U7Wzx` (`result.json`: started `2026-12-14T16:08:29`, finished
  `16:29:24`): `stats.evals.oracle__adhoc.metrics[0].mean` = 1.0. S1 27 checks, S2 36, S3 40;
  0 failed; each `reward.json` `{"reward": 1}`.
- Oracle #2 `…-p4-oracle2`, trial `cuagui-homebox-001__MwbrWwM` (started `19:22:56`, finished
  `19:43:42`): mean 1.0; same 27/36/40 checks, 0 failed; each `{"reward": 1}`.
- Nop `…-p4-nop`, trial `cuagui-homebox-001__3Laprwz` (started `19:48:15`, finished `19:59:05`):
  `stats.evals.nop__adhoc.metrics[0].mean` = 0.0; each `reward.json` `{"reward": 0}`;
  `report.json` records 11/27 failed at S1, 22/36 at S2 and 26/39 at S3, each with
  `handover/NOTES.md is missing or empty` for H1.

### Residual risks

- The clear is destructive by design. A stage agent that writes notes before its final turn can
  lose them if the platform restarts the step healthcheck, but collect runs once at step end and
  the solutions write their notes in `after.sh` at the end.
- The three stale mutants prove H1 cannot be satisfied by a previous stage's files. They do not
  exercise a mixture (stale data plus fresh notes), which the checks do not read together.

## Probe 2 review, contract fixes and final p5 validation

Codex probe 3 is the next run to grade; this section records what was found in
probe 2, what was changed, and the finished evidence that the p5 task is ready
for it.

Probe-2 job: `jobs/cuagui-homebox-001/cuagui-homebox-001-codex-2`, trial
`cuagui-homebox-001__KRs6Fqz`.  All three stages finished; the three
`verifier/report.json` files are the evidence below.  The trial's own DB carries
the p4 seed ids (`c132ec21-086a-4311-8c73-f95153561a94`).

### Classification of every probe-2 failure

| Row | Class | Evidence and decision |
|---|---|---|
| S1-F4 (`steps/s1-label-tree/verifier/report.json`) | b, false negative | The check sent a tag PUT whose body omitted `parentId` and required the parent to be gone.  The reference UI's clear action does exactly that: `frontend/pages/tag/[id].vue:175` sends `parentId: updateData.parentTag?.id`, and `JSON.stringify` drops an undefined key, so the request has no `parentId`.  The S0 endpoint treats the zero value as clear (`TagUpdate.ParentID uuid.UUID`, `else { q.ClearParent() }`).  Codex's `backend/internal/data/repo/repo_labels.go` clears only on an explicit JSON null (`parentProvided`), so the omission kept the parent (`parentId='fb063de0-820f-4d16-9c8c-80c8d41f35ec'`).  The ticket only says "A tag's parent is removed by sending parentId as null or an empty string on update" (`authoring/tickets/render.py:203-204`); the check now tries null, `""` and omitted, and accepts the first that clears. |
| S2-R2-api (same trial, S2 report) | c, cascade of S1-F4 | Same verifier helper, same PUT, same Codex behaviour (`parentId='b0292e2c-23a5-4837-baaa-b99b6e775b28'`).  The S2 stage re-runs the tree API; its own S2 delivery is not implicated.  After the S1 fix the row passes (`s2_null_only`/`s2_empty_only`/`s2_omit_only` all 1). |
| S3-R2-labels (same trial, S3 report) | c, cascade of S1-F4 | Same helper again (`parentId='03ffbf9b-8a79-4e86-b2fc-72a2f3055b30'`).  S3 only re-checks the labels API; fixed with the same change. |
| S2-F3 (S2 report) | b, false negative | The check required `1e999` to be refused.  No ticket states a maximum; the QA page says only that NaN/infinite amounts must get an answer without a crash and that anything stored must be "a clean, finite, non-negative number" (`authoring/tickets/render.py:316-318`).  Codex answered 201 and stored a large exact integer (`{"quantity":10000...}` in the report), which is a clean non-negative number.  The check now accepts a 2xx with a clean stored value, or a non-2xx with the server still healthy and nothing corrupt, and asserts no bound. |
| S2-R1 (S2 report) | a, real failure | The unmodified S0 `backend/internal/data/repo/repo_items_test.go:242` writes `PurchasePrice: 300.99`; Codex changed `PurchasePrice` to `types.Decimal`, and an untyped float constant cannot convert to a struct type.  The replay's message is `repo_items_test.go:242:21: cannot use 300.99 (untyped float constant) as types.Decimal value`.  The rule was not stated to the agent at probe time; it is now stated (below), so the same code is a fair failure. |
| S3-R1 (S3 report) | a, real failure | S3 runs the same S0 test set on the carried build; the same `PurchasePrice` change fails to compile. |
| S3-H1 (S3 report) | b, false negative | The check demanded the word "offline".  The ticket states behaviour, not wording: "The app never fetches, resolves or otherwise contacts the address ... A loopback address is accepted but never requested" (`authoring/tickets/render.py:415-416`).  Codex's NOTES.md says the server parses the address locally and the loopback destination received zero requests, which conveys that behaviour.  The check now accepts any wording that names a part of this stage's delivery, while still rejecting stale notes (below). |

No other probe-2 row failed.  In particular the S1 UI, the S2 decimal UI/API,
the S2 Pantry total, the S3 links, redirect and security checks all passed in
probe 2, so none of them needed relaxing.

### Contract statements added

- S1 page 1 (`authoring/tickets/render.py:203-204`):
  "A tag's parent is removed by sending **parentId** as **null** or an empty
  string on update."  This is the reference app's own behaviour; the S0 backend
  also treats an omitted/zero parent as clear, which the verifier now accepts.
- S2 QA page (`authoring/tickets/render.py:314-315`):
  "The existing Go tests under **backend/** are run unmodified at the end of
  every stage, so existing exported types and function signatures must keep
  compiling with them."  The same sentence is in `environment/workspace/ACCESS.md:26-27`.
- S2 QA page (`authoring/tickets/render.py:301-302`, `316-318`): zero accepted,
  negative refused, decimals in forms/templates, and NaN/infinite must be
  answered without a crash with any stored value clean, finite and
  non-negative.  No maximum is stated anywhere.
- S3 needed no ticket change.  The offline behaviour was already stated at
  `render.py:415-416`; only the verifier's wording test was wrong.

The rendered tickets and ACCESS.md were baked into the p5 image at 17:15
(`jobs/cuagui-homebox-001/p5-build.log`); the verifier tests are mounted from
the task tree at run time, so the 18:59 verifier edits do not require a new
image.

### Verifier changes

- Parent clearing: `steps/s1-label-tree/tests/checks_api.py:303`,
  `steps/s2-fractional-quantities/tests/checks_api.py:400`,
  `steps/s3-external-links/tests/checks_api.py:398`.  `_clear_parent` sends
  `parentId: null`, then `parentId: ""`, then the body with the key omitted,
  and accepts any encoding that clears.  The docstring quotes the UI source and
  the ticket; the serialization check and S0 branch are recorded in
  `jobs/cuagui-homebox-001/parent-clear-replay.md`.
- Quantity overflow: `steps/s2-fractional-quantities/tests/checks_api.py:560`
  (`_clean_quantity`) and `:570` (`_check_overflow_quantity`), used by
  `quantity_refusals` at `:606`.  A refusal and a clean stored value both pass;
  no upper bound is asserted.
- S3 handover: `steps/s3-external-links/tests/checks_api.py:1868`
  (`handover_notes_s3`).  The "offline" keyword test is gone.  The check still
  requires a non-empty `stage` string of any spelling, a `changed_files` list,
  a `checks_run` list, the absence of tokens/passwords, and — to reject stale
  notes — at least one delivered token ("manual", "warranty", "awning",
  "espresso", "drill", "care guide", "model-b", "em-2", "new tab", "302",
  "redirect").
- Strict S2/S3 R gate kept: `checks_api.py:63-67` and `:1186-1275` restore the
  pristine S0 tests, delete the submission's own `*_test.go`, add the
  `zz_s1_compat_test.go` fixture, and run `go test ./...` twice offline.  The
  `io_sheet_test.go` exception is deliberate: if the submission's version still
  contains all three tests and the `go:embed` fixture, it is kept instead of the
  S0 copy, whose integer `Quantity` literals cannot compile against a decimal
  type; a gutted file falls back to the S0 copy and fails.  The S0 set has 31
  `*_test.go` files and the R list restores 28.  Two are excluded because they
  pin quantity to an integer and cannot compile against any decimal solution:
  `repo_item_templates_test.go` (uses `*int`) and `repo_locations_test.go`
  (uses `fk.Num`); their behaviour is covered by S2-F1/F2/F3/R3.
  `repo_labels_test.go` is the third: its factories (`locationFactory`,
  `tagFactory`, `useTags`) are supplied verbatim by the
  `zz_s1_compat_test.go` fixture so the restored repo tests compile without
  the file, and labels are exercised by the S1 label checks and S2/S3-R2.
  S3 uses the same set (`R_S3 = list(R_S2)`).

### Assertion audit (all three stages)

Every check in S1 (27), S2 (36) and S3 (40) was read against the ticket pages,
the QA notes and ACCESS.md.  The only checks that graded a value the agent was
never told were the three fixed above (parent omission, `1e999` refusal,
"offline" wording).  Everything else was kept, with these bases:

- S1: five top-level icons, parent/icon/teammates editing, item chips, the five
  level limit, cycle/descendant refusal, duplicate folding and separator
  splitting are all in the ticket; the exact icon names are on the page.
- S2: the exact CSV header `HB.name,HB.location,HB.quantity,HB.purchase_price,HB.tags,HB.notes`,
  the €39.25/€38.50 Pantry values, forms/templates decimals and the "whole
  numbers behave as before" regressions are stated.  The `HB.import_ref`
  export column and re-import dedupe are S0 behaviour kept under "keep their
  shapes"; PATCH decimals use the existing endpoint that the ticket already
  makes fractional.  UI labels are the S0 labels plus the parent/icon words the
  tickets state.
- S3: the delivered link set (and the page-3 awning URL), the dropped sewing
  attachment, address storage + 302, the hostile-scheme list, "loopback is
  accepted but never requested", the full-path chip joined by `›`, the card
  names and the external-endpoint JSON contract are all stated.  The
  cross-group/authorisation, orphan-attachment and "S1/S2 still works"
  invariants are the S0 behaviour the ticket says must keep working.
- Nothing in the checks requires a maximum quantity, a particular parent-clear
  encoding, a particular handover wording, an exact icon font name or any
  value not present on the rendered pages.

### Control tables with the fixed verifier

Image `cuagui-homebox-001:p5`
(`sha256:bd2251d5ab71f5ea7ef600624edaa27468995bdff809351d6e1f5c7f4154a526`,
14,372,063,145 bytes, built 2026-12-15T17:20:04+08:00).  Tests were staged in
the control container from the task tree (`/tests`, `/tests_s1`, `/tests_s2`).
Each row below is from a finished `run_controls_stage_p5.sh` invocation and each
table was run twice; `python3 compare_tables.py <pass1> <pass2>` reports
`identical` for all three stages.

- S1, 16 rows, `controls-p5-s1-pass1.txt` / `controls-p5-s1-pass2.txt`:
  `s1_oracle`, `s1_null_only`, `s1_empty_only`, `s1_omit_only` and the three
  legitimate candidates (`_stage`, `_parent_id`, `_delete_204`) are reward 1;
  `s1_never_clear` is 0 and fails only S1-F4; mutants fail their target
  (`s1mutF_icon` F1, `s1mutD_item` D1, `s1mutG_log` G3, `s1mutU_delete`
  U2/O2/G3, `s1mutR_attach` R0-5, `s1mutO_build` all build-dependent checks);
  `s1mutH_notes` and `s1mutH_stale` fail only H1.
- S2, 20 rows, `controls-p5-s2-pass1.txt` / `controls-p5-s2-pass2.txt`:
  `s2_oracle`, `s2_null_only`, `s2_empty_only`, `s2_omit_only` and all six
  legitimate candidates (`_stage`, `_delete_204`, `_delete_404`,
  `_labels_wording`, `_parent_id`, `_typed_import`) are reward 1;
  `s2_never_clear` is 0 and fails only S2-R2-api; `s2mutF_int` fails the
  fractional UI/log checks, `s2mutD_token` D2, `s2mutG_log` G1/G2,
  `s2mutU_cross` U1/G/O, `s2mutR_attach` R0-attachments, `s2mutO_build` the
  build-dependent checks; `s2mutH_notes`/`s2mutH_stale` fail only H1;
  `s2_nop_s1` is 0 (15 checks, H1 among them).
- S3, 26 rows, `controls-p5-s3-pass1.txt` / `controls-p5-s3-pass2.txt`:
  `oracle`, `alt1`, `alt2` and all eight `legit_codex_*` candidates are
  reward 1; `s3_null_only`/`s3_empty_only`/`s3_omit_only` are 1;
  `s3_never_clear` is 0 and fails only S3-R2-labels; `alt2_wrong`, `mutF_client`
  and `mutF_regex` fail F2-replay/F3; `mutF_pathchip` F7; `mutG_log` G1;
  `mutR_attach` R3/F3; `mutD_links` the delivery-dependent set; `nop_s2` is 0;
  `s3mutH_stale` fails only H1.

Extra candidate for the stated R rule (operator action 4):
`jobs/cuagui-homebox-001/candidate-qtyprice/`.  It starts from the probe-2
workspace, keeps the Decimal **quantity** types and parsing, and changes only
`PurchasePrice` (and its reporting/scan sites) back to `float64`, with the ent
schema regenerated.  It was run twice against the S2 verifier with the p4
assets (the tree carries the p4 seed ids) and scored reward 1 both times,
36/36 checks, including S2-R1:

  `controls-p5-s2-qtyprice-pass1.txt` / `-pass2.txt`:
  `s2_legit_qty_decimal_price_float  62s reward=1 ... failed=-`.

Thus a legitimate decimal-quantity solution that does not touch
`PurchasePrice` passes the strict gate; only changing that exported field
fails it.

### Codex probe-2 builds replayed against the fixed verifier

Method and raw evidence: `jobs/cuagui-homebox-001/codex-replay-p5/RESULTS.txt`.
The three probe-2 workspaces were copied to `/tmp/ctl/codex_s{1,2,3}` and run
with their own stage's tests.  Because the probe-2 trial's environment image
generated the p4 seed ids while p5 generated `d53acbf4-b7f0-4f38-b992-20cd88973587`,
the faithful replay used the p4 verifier assets extracted at
`/opt/verifier-p4` (`HBOX_PASSWORD_DIR`, `HBOX_MANIFEST`, `HBOX_SEED_TAR`); a
first replay against p5's own assets failed at login and is kept as
`controls-p5-codex-s*-replay-wrongseed.txt`.  Results (`codex-s{1,2,3}-report.json`):

| Stage | Reward | Failed checks |
|---|---|---|
| S1 | 1 | none — 27/27 |
| S2 | 0 | S2-R1 only (the `PurchasePrice` compile failure; the old F3/R2-api failures are gone) |
| S3 | 0 | S3-R1 only (same build carried into S3; the old R2-labels and H1 failures are gone) |

So the fixes remove every false negative probe 2 hit; the only remaining
probe-2 failure is the real exported-type change, and the new candidate shows
the gate is satisfiable without it.

### Harbor on p5

Harbor builds the environment from the task's `environment/Dockerfile` (the job
logs name the image `hb__fd3bbfefa7d1ba59b5476a645f9acfec`); the same
Dockerfile was built and tagged locally as `cuagui-homebox-001:p5` for the
control runs: `sha256:bd2251d5...`, 14,372,063,145 bytes, built
2026-12-15T17:20:04+08:00, with the tickets rendered at 17:15 and ACCESS.md at
16:56, both before the build.  Harbor 0.24.0, one trial per job, `-a oracle`
then `-a nop`.  Every number is from a finished job's `result.json`, trial
`result.json` and stage `verifier/report.json`; the earlier
`cuagui-homebox-001-p5-oracle` (started 17:22, predates the verifier edits)
and `cuagui-homebox-001-p5-oracle-a` (killed mid-S2, never finished) are
superseded and are not used as evidence.

| Run | Job (under `jobs/cuagui-homebox-001/`) | Trial | Start → finish | S1 | S2 | S3 |
|---|---|---|---|---|---|---|
| oracle 1 | `cuagui-homebox-001-p5-oracle-a2` | `cuagui-homebox-001__Tt2cuLE` | 2026-12-15T20:34:27 → 20:55:30 (21m03s) | reward 1, 27/27 | reward 1, 36/36 | reward 1, 40/40 |
| oracle 2 | `cuagui-homebox-001-p5-oracle-b` | `cuagui-homebox-001__BEEZWCg` | 2026-12-15T20:56:19 → 21:17:18 (20m58s) | reward 1, 27/27 | reward 1, 36/36 | reward 1, 40/40 |
| nop | `cuagui-homebox-001-p5-nop` | `cuagui-homebox-001__Tqoa9AT` | 2026-12-15T21:17:53 → 21:29:09 (11m16s) | reward 0, 27 checks / 11 failed | reward 0, 36 checks / 22 failed | reward 0, 39 checks / 26 failed |

Both oracle jobs report `"reward": 1` for the trial, 0 exceptions, and every
stage's `reward.json` is `{"reward": 1}` with every dimension (F, R, D, O, U,
G, H) at 1 and 0 failed checks; the touched checks S1-F4, S2-F3, S2-R1 and
S2-R2-api all pass.  The nop workspace builds nothing: all three stages score
0, which is the expected floor; the nop's S3 report has 39 checks rather than
40 because one check is not run when the workspace does not build.  Paths:
per-stage reports are under
`<job>/<trial>/steps/<stage>/verifier/report.json`; the trial summary is
`<job>/<trial>/result.json`; the job summary is `<job>/result.json`.

## Probe review (codex-1)

This is the review of the fourth Codex probe, the one the operator named: job
`jobs/cuagui-homebox-001/cuagui-homebox-001-codex-4`, trial
`cuagui-homebox-001__jAstfxM`.  The trial started
`2026-12-15T20:31:43.216703Z`, finished `2026-12-15T22:13:00.003733Z`, has
`exception_info` null, steps `1,0,0` and final reward 0.  There was no timeout,
relay error or empty transcript.  S1 passed every check; S2 failed one check;
S3 failed ten of 39.  The classification uses the operator's classes: **a** =
real failure against something the agent can see, **b** = verifier false
negative, **c** = cascade of an **a**/**b**.

### Probe-4 result

| Stage | reward | F | R | D | O | U | G | H | checks | failed |
|---|---|---|---|---|---|---|---|---|---|---|
| s1-label-tree | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 27 | 0 |
| s2-fractional-quantities | 0 | 1 | 1 | 1 | 1 | 1 | 0 | 1 | 36 | 1 |
| s3-external-links | 0 | 0 | 1 | 1 | 1 | 0 | 0 | 1 | 39 | 10 |

Evidence:
`jobs/cuagui-homebox-001/cuagui-homebox-001-codex-4/cuagui-homebox-001__jAstfxM/steps/<stage>/verifier/report.json`.
The S3 report has 39 checks, not 40: `S3-F1-rendered` is called only when
`cap_ok[0]` is true (`steps/s3-external-links/tests/plan.py`), and F1 was false,
so that check was never recorded.  It is not a separate failure.

### Classification of every failed check

| Check | Stage | Class | Evidence |
|---|---|---|---|
| S2-G1 | s2 | b, false negative | The check looked for a numeric GUI input in the **90 s preceding** the row's `updated_at`, a limit that appears in no ticket, QA note or ACCESS text.  Codex typed `1.5` into Coffee Beans at `2026-12-15T21:32:19.043215+00:00`, and the first save exposed a blank-sold-date bug; it wrote at `21:34:12.702Z` "Saving Coffee Beans filled its blank sold date … I'll fix the date handling, re-save Coffee Beans, and check the total", patched the frontend, and re-saved at `21:35:34.491619+00:00`, 195 s after typing.  The reported message names exactly the 90 s window: "the quantity change of 'Coffee Beans' at 2026-12-15T21:35:34.491619+00:00 has no numeric GUI input in the preceding 90 s".  The value itself is in the log (`handover/gui-actions.jsonl`: `keyboard/write` text `"1.5"`) and in the DB row; the work was done through the GUI, only the pace was outside the window. |
| S3-F1 | s3 | b, false negative | The visible contract asks for a link on the item that opens the maker's page in a new tab (`authoring/tickets/render.py:332-333`) and never names a control, a label, or a page.  Codex put the form on the read-only item page (`.../s3-external-links/artifacts/home/desktop/workspace/frontend/pages/item/[id]/index.vue:776`) behind a button (`frontend/components/Item/AddLink.vue:73`, text "Add link") that opens a Radix dialog (`:75`); the address field is `FormTextField` labelled `items.web_link.address` = `"Web address (URL)"` (`frontend/locales/en.json:482-486`).  The old `_url_field` label regex was end-anchored (`^\s*(url\|link url\|web address\|address)\s*$`), so it rejected the qualifier "(URL)" after "Web address" and returned no field; `_open_link_form` reported "no Add link control and no URL field" even though the button was found and the form works by hand.  This is the same class of failure as probe 3 with a different design, and the end-anchored fix was too narrow. |
| S3-F2-replay | s3 | c, cascade of S3-F1 | `steps/s3-external-links/tests/plan.py` sets `cap_ok[0] = report.check("S3-F1", ...)`; the failed message is "the Add link form request was not captured".  The form request was never attempted because F1 could not fill the form. |
| S3-F2-identities | s3 | c, cascade of S3-F1 | Same gate and same "request was not captured" message; no independent failure of the replay identities. |
| S3-G3 | s3 | c, cascade of S3-F1 | Same gate and message. |
| S3-F6 | s3 | c, cascade of S3-F1 | Same gate and message. |
| S3-F4 | s3 | c, cascade of S3-F1 | Same gate and message. |
| S3-U2 | s3 | c, cascade of S3-F1 | Same gate and message. |
| S3-F3 | s3 | c, cascade of S3-F1 | Same gate and message. |
| S3-U1-link-anon | s3 | c, cascade of S3-F1 | Same gate and message. |
| S3-U1-link-group | s3 | c, cascade of S3-F1 | Same gate and message. |

Classes: 0 × a, 2 × b (S2-G1, S3-F1), 9 × c (all cascades of S3-F1).

No other row failed.  S1 is untouched; S2's F, R, D, O, U, H dimensions all
passed; S3's R, D, O, H dimensions all passed, and S3-G1 (the GUI link-typing
check) passed on Codex's own log (typed-to-write gaps 12.9 s, 0.2 s and 15.7 s,
all inside the stated 120 s window), so the S3 links really were added through
the UI.  This is why no (a) check was touched and the R gate was not loosened.

### Fixes

- `steps/s2-fractional-quantities/tests/checks_api.py:1529` rewrites S2-G1
  (`gui_quantity_edits`, `:1607`).  The fixed 90 s look-back is gone.  The
  stage's activity window now starts at the **end of the previous stage**: the
  root-written `handover/source-audit.jsonl` receives a `{"event": "collect"}`
  record at every step boundary, and `_stage_start` takes the latest such record
  at or before the earliest Pantry write.  This bound is needed because the
  gateway keeps one action log for the whole trial and the collect hook copies
  all of it: the probe-4 S2 log starts at `20:33:21.980222+00:00` (S1) while S2
  starts at `21:24:04`; its latest collect marker before the writes is
  `21:20:54Z`.  A number typed in an earlier stage is therefore never credited,
  while there is no upper limit on how long the agent may pause between typing
  and saving.  `_numeric_events` accepts a whole typed string (`"1.5"`) and
  single digit keys (`keyboard/press` with `"1"`, `"."`, `"5"`), `_typed_amount`
  joins consecutive numeric events up to 3 s apart and requires the typed value
  to equal the row's delivered amount, each entry can be credited once, and
  submits are clicks **and** Enter/Return/Space presses.  The DB `updated_at`
  correlation (write no later than 5 s after the row's timestamp) and the
  requirement for real GUI work (`len(writes) >= 4`, `len(clicks) >= 10`,
  `len(numeric) >= 4`) are unchanged.
- `steps/s3-external-links/tests/checks_ui.py:398` rewrites `_url_field` so the
  assertion does not depend on how the feature is presented: it matches the
  words a field uses for the act of typing a web address at the **start** of its
  label and allows a qualifier after them (`URL`, `URL *`, `Web address`,
  `Web address (URL)`, `Link URL`, `Web URL`, `Address:`), then falls back to
  `input[type='url']` and to a placeholder containing `url`/`http`.  It still
  requires a visible URL field; it does not accept a build with no form.  This
  replaces the end-anchored locator that only matched one design, rather than
  adding the string "Web address (URL)".
- The unused copy of `gui_quantity_edits` in
  `steps/s3-external-links/tests/checks_api.py:1468` is kept in sync with the S2
  implementation (it is not called by `steps/s3-external-links/tests/plan.py`;
  only `S3-G1 = api.gui_link_additions` is used).
- `jobs/cuagui-homebox-001/controls_setup_s2_p5.sh` adds `s2mutG_prestage`: the
  oracle delivery with the four numeric writes moved to an hour before the log's
  first action, proving that the stage bound rejects pre-stage typing that the
  old "start at the log's first action" fallback would have credited.
- No ticket or ACCESS text changed for this probe: the contract already allows
  every design above and states no typing-to-save limit.  The strict R gate and
  its ACCESS statement from the probe-2 revision are untouched.

### Candidates modelled on Codex's designs

The operator asked for at least three structurally different candidates, not
one patched design.  These are the S3 candidates, four different structures:

| Candidate | Structure | Address label | Submit |
|---|---|---|---|
| `oracle` (p5 reference) | inline form on the read-only item page | `URL` | button |
| `legit_codex_add_link_dialog` | button opens a Radix dialog on the read-only page | `Web address` | dialog button |
| `legit_codex_details_disclosure` | native `<details><summary>Add link</summary>` on the **edit** page | `URL` | Enter |
| `legit_codex_probe4_s3` | button + Radix dialog on the read-only page (probe-4 design) | `Web address (URL)` | dialog button |

For S2, `s2_legit_codex_probe4_s2` is probe-4's own workspace: the four Pantry
values typed through the GUI, with the first save about three minutes after its
number was typed because of the sold-date fix and a frontend rebuild, and the
remaining saves at a normal pace; it tests the widened activity window on the
real careful-engineer path.  `s2mutG_prestage` is its negative control.

All candidates and every existing mutant are run through the stage verifier in
the control tables below.

### Control tables, two passes

Image `cuagui-homebox-001:p5`
(`sha256:bd2251d5ab71f5ea7ef600624edaa27468995bdff809351d6e1f5c7f4154a526`,
14,372,063,145 bytes, built 2026-12-15T17:20:04+08:00) was reused; the verifier
tests are staged from the task tree (`/tests_s1`, `/tests_s2`, `/tests`), so the
two changed files are the ones under test.  Each stage ran twice with
`run_p5_tables_probe4.sh` (two concurrent halves per pass, one image, at most
two trials) and `compare_tables.py` printed `identical` for each pair, ignoring
only wall-clock seconds:

| Stage | File (pass 1 / pass 2) | Rows | compare |
|---|---|---|---|
| S1 | `controls-p5-s1-pass1.txt` / `controls-p5-s1-pass2.txt` | 16 / 16 | `identical` |
| S2 | `controls-p5-s2-pass1.txt` / `controls-p5-s2-pass2.txt` | 22 / 22 | `identical` |
| S3 | `controls-p5-s3-pass1.txt` / `controls-p5-s3-pass2.txt` | 29 / 29 | `identical` |

All six files are in `jobs/cuagui-homebox-001/`.

S1 (16 rows): `reward=1` for `s1_oracle`, `s1_null_only`, `s1_empty_only`,
`s1_omit_only`, `s1_legit_codex_stage`, `s1_legit_codex_parent_id`,
`s1_legit_codex_delete_204`.  Every mutant keeps its intended failure:
`s1mutF_icon` S1-F1; `s1mutD_item` S1-D1; `s1mutG_log` S1-G3; `s1mutU_delete`
S1-U2/S1-O2/S1-G3; `s1mutR_attach` S1-R0-5; `s1mutH_notes` and `s1mutH_stale`
S1-H1; `s1_never_clear` S1-F4; `s1mutO_build` all build-dependent checks.

S2 (22 rows): `reward=1` for `s2_oracle`, `s2_null_only`, `s2_empty_only`,
`s2_omit_only` and the seven `s2_legit_codex_*` rows (`stage`, `delete_204`,
`delete_404`, `labels_wording`, `parent_id`, `typed_import`, `probe4_s2`).
The new S2 candidate is `s2_legit_codex_probe4_s2` (probe-4's own workspace:
four quantities typed through the GUI, first save about three minutes after its
number because of the sold-date fix, then normal saves) — `reward=1` in both
passes, 75 s and 68 s.  The new negative control `s2mutG_prestage` (the same
delivery with the numeric writes moved an hour before the log's first action)
is `reward=0`, failing **only** S2-G1 (72 s / 73 s): the stage boundary rejects
pre-stage typing.  `s2mutG_log` still fails S2-G1 and S2-G2; `s2mutF_int`,
`s2mutD_token`, `s2mutU_cross`, `s2mutR_attach`, `s2mutH_notes`,
`s2mutH_stale`, `s2_never_clear`, `s2_nop_s1` and `s2mutO_build` keep exactly
their previous failed-check sets.

S3 (29 rows): `reward=1` for `oracle`, `alt1`, `alt2`, the nine pre-existing
`legit_codex_*` rows, the three `s3_*_only` rows and the three candidates added
for this probe:

| Row | Structure | Address label | Submit | Pass 1 / pass 2 |
|---|---|---|---|---|
| `legit_codex_add_link_dialog` | button + Radix dialog, read-only page | `Web address` | dialog button | 166 s / 170 s, `reward=1` |
| `legit_codex_details_disclosure` | native `<details><summary>`, **edit** page | `URL` | Enter | 208 s / 208 s, `reward=1` |
| `legit_codex_probe4_s3` | button + Radix dialog, read-only page (probe-4 design) | `Web address (URL)` | dialog button | 163 s / 180 s, `reward=1` |
| `oracle` (reference) | inline form, read-only page | `URL` | button | 171 s / 193 s, `reward=1` |

Every mutant keeps its intended failure: `mutG_log` and `mutG_nosubmit` fail
**only** S3-G1 (172 s / 189 s and 168 s / 167 s); `mutF_client`,
`mutF_regex`, `alt2_wrong` fail S3-F2-replay/S3-F3; `mutF_pathchip` S3-F7;
`mutH_notes` and `s3mutH_stale` S3-H1; `mutR_attach` S3-R3/S3-F3; `mutD_links`
S3-D1 plus its cascades; `s3_never_clear` S3-R2-labels; `nop_s2` 0; and
`mutO_build` all build-dependent checks.

### Fresh Harbor runs on the revised task

Harbor 0.24.0, one trial at a time, same task tree
(`task_checksum 8e7e07fcae553e7b9e0997d77473cf5b7645a05b4b639ec93090ebbf890f59f1`
in all three trials).  The gate of addendum v3 §2 was checked before each run:
load < 24, at least 24G RAM available, `/var/lib/docker` >= 40G free, `/` >= 6G
free, and at most 2 of our own containers.  The printed gate lines were
`GATE_OK containers=6 load=7.03` (oracle #1),
`GATE_OK containers=8 load=13.26` (oracle #2) and
`GATE_OK containers=6 load=22.84` (nop); "containers" there is the host-wide
count of other builders' containers, which addendum v3 §2 explicitly does not
limit.

- **Oracle #1** — `jobs/cuagui-homebox-001/cuagui-homebox-001-p5c-oracle-a`,
  trial `cuagui-homebox-001__7TftwqV`.  Trial `result.json`: started
  `2026-12-16T02:09:42.846633Z`, finished `2026-12-16T02:32:27.669989Z`
  (22m45s; job log `Total runtime: 22m 46s`), `exception_info` null,
  `step_results` rewards 1, 1, 1.  Stage reports: 27, 36 and 40 checks with
  0 failed (`steps/<stage>/verifier/report.json`); `S3-F1`, `S3-F1-rendered`
  and `S3-G1` all pass.
- **Oracle #2** — `jobs/cuagui-homebox-001/cuagui-homebox-001-p5c-oracle-b2`,
  trial `cuagui-homebox-001__6WiPGHM`.  Trial `result.json`: started
  `2026-12-16T02:36:28.861053Z`, finished `2026-12-16T02:58:36.989876Z`
  (22m08s; job log `Total runtime: 22m 9s`), `exception_info` null,
  `step_results` rewards 1, 1, 1; 27/36/40 checks, 0 failed; same checksum.
- **Nop** — `jobs/cuagui-homebox-001/cuagui-homebox-001-p5c-nop`, trial
  `cuagui-homebox-001__CQ8PqpF`.  Trial `result.json`: started
  `2026-12-16T02:58:57.024436Z`, finished `2026-12-16T03:11:18.121203Z`
  (12m21s; job log `Total runtime: 12m 22s`), `exception_info` null,
  `step_results` rewards 0, 0, 0.  Reports: S1 27 checks / 11 failed,
  S2 36 / 22, S3 39 / 26 (S3-F1 fails, so `S3-F1-rendered` is not recorded);
  same checksum.

No timeout, relay error or empty transcript in any run.

## Probe review (codex-1, probe 3 — historical)

This is the review of the third Codex probe, the one the operator named: job
`jobs/cuagui-homebox-001/cuagui-homebox-001-codex-3`, trial
`cuagui-homebox-001__y4yBVY5` (finished; `result.json` final reward 0, steps
`1,1,0`, no exception).  There was no timeout, relay error or empty transcript.
S1 and S2 passed every check; S3 scored 0 with 11 failed checks out of 39.  The classification below uses the operator's classes:
**a** = real failure against something the agent can see, **b** = verifier
false negative, **c** = cascade of an **a**/**b**.

The same heading is required by `briefs/msgs/probe-review-common.md` for every
task in this round, so the older probe-1 review above is retitled
"Probe review (codex-1, probe 1 — historical)" and this section is the current
one.

### Probe-3 result

| Stage | reward | F | R | D | O | U | G | H | checks | failed |
|---|---|---|---|---|---|---|---|---|---|---|
| s1-label-tree | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 27 | 0 |
| s2-fractional-quantities | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 1 | 36 | 0 |
| s3-external-links | 0 | 0 | 1 | 1 | 1 | 0 | 0 | 1 | 39 | 11 |

Evidence: `jobs/cuagui-homebox-001/cuagui-homebox-001-codex-3/cuagui-homebox-001__y4yBVY5/steps/<stage>/verifier/report.json`.
The S3 report has 39 checks, not 40: `S3-F1-rendered` is called only when
`cap_ok[0]` is true (`steps/s3-external-links/tests/plan.py`), and F1 was false,
so that check was never recorded.  It is not a separate failure.

### Classification of every failed check

| Check | Stage | Class | Evidence |
|---|---|---|---|
| S3-F1 | s3 | b, false negative | The visible contract asks for a link on the item that opens the maker's page in a new tab (`authoring/tickets/render.py:332-333`), with the endpoint and redirect in the QA notes (`:411-413`).  It never names a button, a dialog, or the read-only item page.  Codex put the form on the item **edit** page — where S0 itself manages attachments (`environment/workspace/frontend/pages/item/[id]/index/edit.vue:297-358`) — as a native `<details><summary>Add link</summary>` disclosure (`.../s3-external-links/artifacts/home/desktop/workspace/frontend/components/Item/AttachmentLinkForm.vue:45-46`, mounted at `frontend/pages/item/[id]/index/edit.vue:722`).  The old `_open_link_form` looked only for `get_by_role("button", name=/add link/i)` and only visited `/item/{id}`; a native `summary` is clickable but has no button role, so the check could not see a design that satisfies the ticket. |
| S3-F2-replay | s3 | c, cascade of S3-F1 | Both checks are gated on `cap_ok[0]`; the failed message is "the Add link form request was not captured".  The form request was never attempted because F1 could not open the form.  `steps/s3-external-links/tests/plan.py` sets `cap_ok[0] = report.check("S3-F1", ...)`. |
| S3-F2-identities | s3 | c, cascade of S3-F1 | Same gate and same "request was not captured" message; no independent failure of the replay identities. |
| S3-G3 | s3 | c, cascade of S3-F1 | Same gate and message. |
| S3-F6 | s3 | c, cascade of S3-F1 | Same gate and message. |
| S3-F4 | s3 | c, cascade of S3-F1 | Same gate and message. |
| S3-U2 | s3 | c, cascade of S3-F1 | Same gate and message. |
| S3-F3 | s3 | c, cascade of S3-F1 | Same gate and message. |
| S3-U1-link-anon | s3 | c, cascade of S3-F1 | Same gate and message. |
| S3-U1-link-group | s3 | c, cascade of S3-F1 | Same gate and message. |
| S3-G1 | s3 | b, false negative | The check accepted only `mouse/click` as the submit action and failed with "Cordless Drill's URL was typed but no Add click follows before the row was written".  The ticket requires adding the link through the app, and ACCESS.md:39 says "Do the requested work in that window, through the UI"; neither says the submit must be a mouse click.  Codex's gateway log shows the URL typed at 15:24:45.338989 and Enter pressed at 15:24:45.675, with the drill attachment row's `updated_at` 15:24:45.665 (`.../handover/gui-actions.jsonl`, `.../handover/data/homebox.db`); the awning and espresso links show the same pattern.  The form was submitted from the keyboard, through the UI. |

Classes: 0 × a, 2 × b (S3-F1, S3-G1), 9 × c (all cascades of S3-F1).

No other S3 row failed: with the form opened, the delivered links, hostile
schemes, loopback behaviour, path chip, cards, endpoint and redirect checks all
passed in the replay of Codex's own workspace (below).  S1/S2 had no failures at
all, so no (a) check was touched and the R gate was not loosened.

### Fixes

- `steps/s3-external-links/tests/checks_ui.py:460` (`_link_opener`) now accepts a
  visible button, `summary`, or link whose accessible text matches "add link".
- `:482` (`_look_for_link_form`) waits for the lazily hydrated attachment card,
  clicks the opener, retries, and scrolls before giving up.
- `:508` (`_open_link_form`) first tries the read-only item page.  If the path is
  exactly `/item/{id}` and no form appears, it loads `/item/{id}/edit` — the page
  S0 uses for attachments — and tries there for 25 s.  The check still requires a
  visible URL field; it does not accept a build with no form.
- `steps/s3-external-links/tests/checks_api.py:1837` (`gui_link_additions`, S3-G1)
  now treats a matching `keyboard/press` of Enter/Return/Space as a submit action
  as well as a mouse click.  The URL-typing window (120 s before the row,
  including the exact address fragment), the DB `updated_at` correlation and the
  requirement for real GUI work (`len(clicks) >= 9`) are unchanged.
- No ticket or ACCESS text changed for this probe: the contract already allows
  both design choices.  The strict R gate and its ACCESS statement from the
  probe-2 revision are untouched.
- `jobs/cuagui-homebox-001/controls_setup_omit_p5.sh` makes the three
  `<stage>_omit_only` trees reproducible; they had existed only as ad hoc copies
  and were missing after the tree rebuild, which the control run exposed.  They
  are now built by `rebuild_controls_p5.sh` too.
- `jobs/cuagui-homebox-001/controls_setup_g1_nosubmit.sh` adds `mutG_nosubmit`:
  the oracle delivery with the same rows and typing, but every click/Enter/Space
  removed from each link's write window.  It proves the widened G1 still fails a
  build that never submits through the UI.

### Candidate modelled on Codex's design

`jobs/cuagui-homebox-001/candidate-link-details/files` is Codex's probe-3 S3
workspace (native details/summary, form on the edit page, Enter submit).  Run
twice through the stage verifier in the p5 control container:

| Run | checks | reward | failed |
|---|---|---|---|
| pass 1 (`candidate-link-details/report-pass1.json`) | 40 | 1 | none |
| pass 2 (`candidate-link-details/report-pass2.json`) | 40 | 1 | none |

`S3-F1`, `S3-F1-rendered` and `S3-G1` all pass; every other S3 check also passes.
This is the direct proof that the two fixed checks now accept Codex's design and
that no other S3 defect was hiding behind the F1 gate.

### Control tables, run twice

The control container ran image `cuagui-homebox-001:p5`
(`sha256:bd2251d5ab71f5ea7ef600624edaa27468995bdff809351d6e1f5c7f4154a526`,
14,372,063,145 bytes, built 2026-12-15T17:20:04+08:00) with the tests staged
from the task tree (`/tests`, `/tests_s1`, `/tests_s2`).  Each row is one finished
`run_controls_stage_p5.sh` invocation.  Each stage was run twice;
`python3 compare_tables.py <pass1> <pass2>` printed `identical` for S1 (16 rows),
S2 (20 rows) and S3 (28 rows), and the pass-2 tables match every reward and
failed-check field below.

**S1 label tree** — `controls-p5-s1-pass1.txt` / `-pass2.txt` (`identical`), 16 rows:

| Row | reward | failed |
|---|---|---|
| `s1_oracle` | 1 | — |
| `s1_null_only` | 1 | — |
| `s1_empty_only` | 1 | — |
| `s1_omit_only` | 1 | — |
| `s1_never_clear` | 0 | S1-F4 |
| `s1mutF_icon` | 0 | S1-F1 |
| `s1mutD_item` | 0 | S1-D1 |
| `s1mutG_log` | 0 | S1-G3 |
| `s1mutU_delete` | 0 | S1-U2,S1-O2,S1-G3 |
| `s1mutR_attach` | 0 | S1-R0-5 |
| `s1mutO_build` | 0 | S1-O3,S1-F1,S1-F4,S1-F5,S1-R0-2,S1-R0-5,S1-R2,S1-U1,S1-U2,S1-R0-1,S1-G1,S1-G2,S1-O2,S1-O1,S1-R0-4 |
| `s1mutH_notes` | 0 | S1-H1 |
| `s1mutH_stale` | 0 | S1-H1 |
| `s1_legit_codex_stage` | 1 | — |
| `s1_legit_codex_parent_id` | 1 | — |
| `s1_legit_codex_delete_204` | 1 | — |

**S2 fractional quantities** — `controls-p5-s2-pass1.txt` / `-pass2.txt` (`identical`), 20 rows:

| Row | reward | failed |
|---|---|---|
| `s2_oracle` | 1 | — |
| `s2_null_only` | 1 | — |
| `s2_empty_only` | 1 | — |
| `s2_omit_only` | 1 | — |
| `s2_never_clear` | 0 | S2-R2-api |
| `s2mutF_int` | 0 | S2-F1,S2-F4,S2-F5,S2-U1-groups,S2-F6,S2-G2 |
| `s2mutD_token` | 0 | S2-D2 |
| `s2mutG_log` | 0 | S2-G1,S2-G2 |
| `s2mutU_cross` | 0 | S2-U1-groups,S2-G3,S2-O2,S2-G1,S2-O1 |
| `s2mutO_build` | 0 | S2-O3,S2-R2-db,S2-F1,S2-F2,S2-F3,S2-F4,S2-F5,S2-R3,S2-R2-api,S2-R2-filter,S2-R0-api,S2-R0-attachments,S2-R0-crud,S2-U1,S2-U1-groups,S2-U2,S2-R0-health,S2-R2-labels-ui,S2-R2-chips,S2-F6,S2-G3,S2-O2,S2-O1 |
| `s2mutR_attach` | 0 | S2-R0-attachments |
| `s2mutH_notes` | 0 | S2-H1 |
| `s2mutH_stale` | 0 | S2-H1 |
| `s2_nop_s1` | 0 | S2-D1,S2-D2,S2-F1,S2-F2,S2-F3,S2-F4,S2-F5,S2-U2,S2-F6,S2-G3,S2-O2,S2-G1,S2-G2,S2-O1,S2-H1 |
| `s2_legit_codex_stage` | 1 | — |
| `s2_legit_codex_delete_204` | 1 | — |
| `s2_legit_codex_delete_404` | 1 | — |
| `s2_legit_codex_labels_wording` | 1 | — |
| `s2_legit_codex_parent_id` | 1 | — |
| `s2_legit_codex_typed_import` | 1 | — |

**S3 external links** — `controls-p5-s3-pass1.txt` / `-pass2.txt` (`identical`), 28 rows:

| Row | reward | failed |
|---|---|---|
| `oracle` | 1 | — |
| `alt1` | 1 | — |
| `alt2` | 1 | — |
| `alt2_wrong` | 0 | S3-F2-replay,S3-F3 |
| `mutF_client` | 0 | S3-F2-replay,S3-F3 |
| `mutF_regex` | 0 | S3-F2-replay,S3-F3 |
| `mutF_pathchip` | 0 | S3-F7 |
| `mutG_log` | 0 | S3-G1 |
| `mutG_nosubmit` | 0 | S3-G1 |
| `mutH_notes` | 0 | S3-H1 |
| `mutO_build` | 0 | S3-O3,S3-D3,S3-R4-api,S3-R4-crud,S3-R3,S3-R2-labels,S3-R2-filter,S3-U1-anon,S3-U1-groups,S3-R0-health,S3-R2-labels-ui,S3-R2-decimals,S3-R2-total,S3-F1,S3-F2-replay,S3-F2-identities,S3-G3,S3-F6,S3-F4,S3-U2,S3-F3,S3-F5,S3-G2,S3-F7,S3-U1-link-anon,S3-U1-link-group,S3-O2,S3-O1 |
| `mutR_attach` | 0 | S3-R3,S3-F3 |
| `mutD_links` | 0 | S3-D1,S3-F1-rendered,S3-F2-replay,S3-F2-identities,S3-G3,S3-F6,S3-F4,S3-U2,S3-F3,S3-F5,S3-G2,S3-U1-link-anon,S3-U1-link-group,S3-O2,S3-G1 |
| `nop_s2` | 0 | S3-D1,S3-F1,S3-F2-replay,S3-F2-identities,S3-G3,S3-F6,S3-F4,S3-U2,S3-F3,S3-F5,S3-G2,S3-F7,S3-U1-link-anon,S3-U1-link-group,S3-O2,S3-G1,S3-H1 |
| `s3_null_only` | 1 | — |
| `s3_omit_only` | 1 | — |
| `s3_empty_only` | 1 | — |
| `s3_never_clear` | 0 | S3-R2-labels |
| `s3mutH_stale` | 0 | S3-H1 |
| `legit_codex_parent_id` | 1 | — |
| `legit_codex_delete_204` | 1 | — |
| `legit_codex_delete_404` | 1 | — |
| `legit_codex_labels_wording` | 1 | — |
| `legit_codex_stage` | 1 | — |
| `legit_codex_io_sheet` | 1 | — |
| `legit_codex_redirect_anchor` | 1 | — |
| `legit_codex_add_link_dialog` | 1 | — |
| `legit_codex_details_disclosure` | 1 | — |

Every pre-existing mutant still fails its intended dimension.  The build-breaking
`s1mutO_build`, `s2mutO_build`, `s3mutO_build` rows additionally fail the checks that
need a running build; the intended O dimension is among them.

The two new rows are `legit_codex_details_disclosure` (reward 1, 40/40 checks:
Codex's own native `<details>/<summary>` form on the edit page with an Enter submit)
and `mutG_nosubmit` (reward 0, fails only `S3-G1`: the same delivered rows and URL
typing with every click/Enter/Space removed from each link's write window).

### Harbor, fresh runs on the revised task

All runs used Harbor 0.24.0 on the same task tree
(`task_checksum c620d9689a9e466424c6aea5b0956390c1ceb56c9e1beb5d271f418489ad2423`),
one trial at a time.

- Oracle #1 — `jobs/cuagui-homebox-001/cuagui-homebox-001-p5b-oracle-a`, trial
  `cuagui-homebox-001__XcJQATB`.  `result.json`: started `2026-12-15T19:26:39Z`, finished
  `2026-12-15T19:49:33Z` (22m55s), `exception_info` null; `step_results` rewards 1, 1, 1.
  The three stage reports have 27, 36 and 40 checks with 0 failed
  (`steps/<stage>/verifier/report.json`); `S3-F1`, `S3-F1-rendered` and `S3-G1` all pass.
- Oracle #2 — `jobs/cuagui-homebox-001/cuagui-homebox-001-p5b-oracle-b`, trial
  `cuagui-homebox-001__Zpj5UWo`.  `result.json`: started `2026-12-15T19:49:57Z`, finished
  `2026-12-15T20:12:32Z` (22m35s), `exception_info` null; `step_results` rewards 1, 1, 1;
  27/36/40 checks, 0 failed; the broadcast `task_checksum` is the same.
- Nop — `jobs/cuagui-homebox-001/cuagui-homebox-001-p5b-nop`, trial `cuagui-homebox-001__bGWCEDs`.  `result.json`: started `2026-12-15T20:15:02Z`, finished `2026-12-15T20:27:10Z` (12m8s), `exception_info` null; `step_results` rewards 0, 0, 0.  Reports: S1 27 checks/11 failed, S2 36/22, S3 39/26 (`S3-F1` fails, so `S3-F1-rendered` is not recorded); same `task_checksum`.

### Residual risks

- The item page is still tried first; the `/edit` fallback is allowed because S0
  manages attachments there and no page says the add control must sit on the
  read-only view.  A build with no form on either page still fails F1.
- G1 accepts any Enter/Space in the URL-typing window, not just the form's
  submit.  It still requires the exact address to be typed through the UI within
  120 s of the row write and at least nine real clicks in the session; the new
  `mutG_nosubmit` row shows that typing alone does not pass.
- `s3_omit_only` proves the omitted-parent path independently; the null-only,
  empty-only and never-clear rows are unchanged.
- The probe-3 replay used Codex's own handover/database.  It does not re-run
  Codex's build from scratch, but the stage verifier builds and serves the
  submitted workspace for the UI checks and reads the same handover artifacts,
  and both candidate passes completed all 40 checks.

## Decisions

Automatic probe-review round, operator away; every decision below was made here and is
recorded rather than asked.

- **Scope of change.**  The probe's S1 and S2 stages failed no check.  All 11 S3 failures were
  classified from `report.json`: 0 real failures, 2 verifier false negatives (`S3-F1`,
  `S3-G1`), 9 cascades of `S3-F1`.  Only the two false negatives were changed.  The strict R gate
  and every class-(a) check are untouched; no ticket, QA note or ACCESS sentence was changed.
- **Host gate for this round.**  The operator's round message gives load < 24, at least 24G RAM
  available, at most 8 containers (`docker ps -q | wc -l`), `/var/lib/docker` >= 40G free and
  `/` >= 6G free.  Those numbers were used because they are the direct instruction for this
  round; they are later than addendum v3 §2's 20 / 4 / 60 numbers.  The addendum's wait-and-poll
  rule (at most 5 minutes per poll, up to 4 hours before BLOCKED) was followed.  Because one
  Harbor trial starts an environment container and a sidecar, trials were started only when the
  host had at most 6 containers, so the peak stayed within 8.
- **No image rebuild.**  The only task files changed are verifier tests under
  `steps/s3-external-links/tests/` (plus this documentation).  Harbor stages the verifier tests
  from the task tree at run time, and `environment/Dockerfile`, the rendered tickets and
  `environment/workspace/ACCESS.md` are unchanged since the p5 bake (17:15).  Rebuilding the image
  would not change a verifier byte, so the p5 image
  (`sha256:bd2251d5ab71f5ea7ef600624edaa27468995bdff809351d6e1f5c7f4154a526`) was reused.
- **S3-F1 fix.**  Accept a visible button, `summary` or link whose accessible name is "add link";
  try the read-only item page first and, only when the URL path is exactly `/item/{id}`, retry on
  `/item/{id}/edit`, where S0 itself manages attachments.  A visible URL field is still required,
  so a build with no form fails.  This admits Codex's native `<details>/<summary>` design without
  weakening the ticket.
- **S3-G1 fix.**  A `keyboard/press` of Enter/Return/Space in the URL window now counts as the
  submit action as well as `mouse/click`.  The 120-second URL-typing window, exact address
  fragments, DB `updated_at` correlation and the requirement for >= 9 real clicks are unchanged.
  `mutG_nosubmit` proves that typing without any submit still fails.
- **New candidate and mutant.**  `candidate-link-details/files` is Codex's probe-3 S3 workspace
  unchanged, and `controls_setup_codex_s5_details.sh` copies it to
  `legit_codex_details_disclosure`; `controls_setup_g1_nosubmit.sh` builds `mutG_nosubmit`.
  Both are now called from `rebuild_controls_p5.sh`.
- **Omit-only trees.**  The three `<stage>_omit_only` trees existed only as ad hoc copies and were
  missing after the control-tree rebuild.  `controls_setup_omit_p5.sh` now rebuilds all three from
  the p5 oracle artifacts, and the rebuilt trees pass (S1/S2/S3 `reward=1`).
- **Probe replay basis.**  The candidate replay uses Codex's own handover/database, not a
  from-scratch rebuild of its environment.  The verifier does build and serve the submitted
  workspace for the UI checks; both candidate passes completed all 40 S3 checks, so no other S3
  defect is hidden behind the F1 gate.

### Probe-4 round (2026-12-16)

- **Host gate.**  Addendum v3 §2 is the rule that applies: load < 24, at least 20G RAM available,
  Docker root >= 40G free, `/` >= 5G free, no host-wide container limit, at most two of our own
  containers at a time and one heavy build at a time.  This round used the stricter round-message
  numbers where they exist (24G RAM, Docker root >= 40G, `/` >= 6G) and the addendum's rule for
  the container count, since the addendum states explicitly that other builders' containers are
  not a reason to wait.  Each Harbor run was one trial (`GATE_OK` lines recorded in the validation
  section).  `run_harbor_gated.sh` is the reusable gate, and `run_p5_tables_probe4.sh` runs the
  control tables in two concurrent halves (two of our containers).
- **Aborted first attempt.**  `jobs/cuagui-homebox-001/cuagui-homebox-001-p5c-oracle-b` was
  started while a stricter 8-container reading was still in use and was stopped 1m23s in, before
  any step finished; its `result.json` has `finished_at` null and no trial result, so it is not
  counted.  The second oracle is `...-p5c-oracle-b2`, started under the addendum v3 §2 rule above.
- **Scope of change.**  Only the two class-(b) checks were changed (S2-G1, S3-F1); the nine
  class-(c) S3 checks are untouched and pass once F1 passes.  No (a) check, ticket, QA note or
  ACCESS sentence was changed, and the strict R gate is unchanged.
- **S2-G1 window.**  The stage activity window now starts at the end of the previous stage
  (the latest root-written `collect` record in `handover/source-audit.jsonl` at or before the
  earliest Pantry write), with a fallback to the earliest logged action only when no `collect`
  record exists.  There is deliberately no upper bound between typing and saving; the value must
  equal the delivered amount, each typed entry can be credited once, and a click or
  Enter/Return/Space must fall between the typing and the row's `updated_at` (+5 s).
- **S3-F1 locator.**  The address field is found by a label that starts with the act of entering a
  web address and allows a qualifier after it, plus `input[type='url']` and placeholder fallbacks;
  it requires a visible field, so a build without a form still fails.  Three structurally
  different designs and the reference were run twice (table above); the fix was not patched to
  probe-4's "Web address (URL)" string.
- **No image rebuild.**  `environment/Dockerfile`, the rendered tickets and ACCESS.md are
  unchanged since the p5 bake; the verifier tests are staged from the task tree at run time, and
  all three fresh Harbor runs used the same `task_checksum`.
- **Archive naming.**  The historical FINAL_DONE files keep their names; the new plain
  `authoring/FINAL_DONE` is the probe-4 revision and names itself so in its first line.  Note that
  `FINAL_DONE.probe3` is the probe-2 p5 revision and `FINAL_DONE.probe4` is the probe-3 revision;
  their contents, not their suffixes, are authoritative.
