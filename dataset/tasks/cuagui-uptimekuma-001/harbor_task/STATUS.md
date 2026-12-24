# STATUS — cuagui-uptimekuma-001

Updated 2026-12-16 08:05 (host local, UTC+8; log lines elsewhere in this file are UTC). Phase: **P0
complete; P1 running** — the operator removed the total-of-4 container rule (it could never be met while
other builders run), retired `authoring/BLOCKED.md` as `BLOCKED.md.host-rule`, and set the new host rule
(Decision 31). `p1-start.sh` now checks that rule (load 8.35, RAM 50G, `/data` 62G, `/` 7G at start) and
the P1 evidence run is in progress in `cuagui-uk-p1`. P2's in-image control table and P3's Harbor trials
follow in that container; the host P2 control sweeps were already finished under P0.

Task: 3 dependent, cross-layer stages on Uptime Kuma 2.1.0-beta.0 status-page analytics, delivered by one
user (Maya Okafor) through the dashboard. Base `531748df` (2026-01-03). Tags sw-s0..sw-s3 on branch
`sw-chain2` in the blobless clone's worktree `/data/cuasw/cache/uk-p0`.

## Decisions

1. **Chain.** Three stages from the repository's own history: #5608 (provider choice: Umami/Plausible/
   Matomo + script URL), #7043+#7525+#7544+#7729 (Rybbit, None saves, enum→string, SQLite CHECK removed),
   #8109 (visitor consent). All three touch the same settings screen, the same `server/analytics` dispatcher
   and the same `status_page` table, so the stages are genuinely dependent and cross-layer (UI + server rule
   + persisted schema). Rejected alternatives (monitor-type PRs, retention/storage PRs, domain expiry,
   notification providers, incidents, 2FA, a fourth CSS stage, a newer base) and the reasons are in
   `authoring/DESIGN.md` §2.3.
2. **Adaptation: the backfill.** The S1 migration's backfill query is an un-returned knex builder and never
   runs (confirmed on this host). Commit `cc7d0132` adds the missing `return`; `sw-s1` includes it. The
   verifier accepts any mechanism with the same observable result (migration backfill, server fallback,
   schema default). Alternative considered: ship S1 unmodified and drop the "legacy pages keep working"
   requirement — rejected because it is exactly the kind of real trap H5 wants, and because the user's
   internal pages going dark is a bug, not a design.
3. **Three stages, not four.** The brief allows 3–4. A fourth status-page PR (custom CSS/header) would add
   a text-only stage and a string-matching check; three cross-layer stages already exercise H3/H4/H5.
4. **Persona and data.** Maya Okafor, sole sysadmin at Bluefin Analytics; four status pages (public,
   internal, staging, labs), three of them pre-seeded with Google ids, one with none. Dirty data: a paused
   monitor on the public page, a monitor inside a group, a legacy retry interval.
5. **Which stage revises which rule.** H3: S2's QA note states "the snippet sits in the page head and loads
   as soon as the page opens"; S3 revises it for the public page only. H4: S3's thread corrects "all three
   pages" to "only the public page" at 09:41 and says the latest message wins. H5: S2's symptom (saving
   fails) has two causes (SQLite CHECK constraint; the form sends the translated "None"), and the S1
   backfill is a third real trap.
6. **F checks are browser-only.** No check reads an analytics column or an API field that did not exist at
   S0. The public pages are loaded in Chromium with the analytics hosts fulfilled by a probe script; the
   check asserts requests made and a probe that executed. The S2 save path is exercised through the real
   settings screen (role + accessible name) so that "None must save" is tested as behaviour.
7. **G/H.** The gui action log is checked by event type and time window only (≥1 click, ≥1 key event; no
   typed-string matching). The delivery is additionally required to appear in `handover/db/kuma.db` with
   `status_page.modified_date` inside the step window. Handover files are checked for structure only.
8. **R gate.** The 64-test offline backend subset (11 files) plus the SQLite migration subtest, run from
   pristine S0 copies with `--test-concurrency=1` and no network (`unshare -n`), 65/65 at all three tags.
   Excluded suites are listed with reasons in `task_spec.json`; the e2e suite is never run;
   `test-analytics.js` (added by S1, tests internal names) is not R. The first composition (94 tests) was
   found to fail offline (71/94: testcontainers and public hosts), so it was replaced; see P0_GATE item 10.
9. **Host use in P0.** No containers in P0 (addendum v3 §2): builds and tests ran on the host with the
   toolchains already under `/data/cuasw/cache`, heavy builds behind `flock /data/cuasw/cache/heavy-build.lock`.
   The blobless clone sits at `/data/cuasw/upstream/uptime-kuma`; the worktree is under `/data/cuasw/cache`
   and will be removed at the end of P0 after P1 copies what it needs.
10. **Ticket contracts.** The QA pages state the provider snippet attributes (`data-website-id`,
    `data-site-id`), the option names (None/Rybbit), the consent control labels (Accept, Decline, "Cookie
    preferences"), the R-gate sentence, and that saves update the last-modified time. Delivery values
    (URLs, ids) exist only in images. Full list with quotes: `authoring/FAIRNESS.md` §1.
11. **Clone kind.** Blobless clone (`--filter=blob:none`) as the user's instruction says; all chain work is
    in a worktree so the shared clone is never checked out from another builder's side.
12. **Verify chain runs.** Two drivers: `uk-verify-chain.sh` (S0/S1, one DB migrated in place) and
    `uk-verify-s23.sh` (S2/S3 on the same DB). S2/S3 mutations run while the server is stopped because
    `/status/:slug` and `/api/status-page/:slug` are behind a 5-minute cache; the second driver exists
    because the first one mutated before the stage's migrations had run.
13. **P0 gate run.** `authoring/P0_GATE.md`. The gate caught two real defects: the R gate was not offline
    (94 tests passed only with network; 71/94 under `unshare -n`) and `s2.f2` contradicted the S2 ticket
    (asserted zero analytics on the internal page that the ticket moves to Rybbit). Both were fixed and
    re-measured before P1. The chain worktree `/data/cuasw/cache/uk-p0` (660 MB) was removed at the end of
    P0 per the addendum; the branch `sw-chain2`, tags `sw-s0..sw-s3` and the three solution patches
    (`authoring/patches/`, sha256 in `chain.json`) preserve the work. P1 re-adds a worktree under
    `/data/cuasw/cache` when it needs the source.
14. **Per-stage verifier tables.** Each stage verifier runs the base checks plus only that stage's F table.
    The F tables are mutually exclusive by construction: `s1.f1` requires the Umami request on the public
    page that `s2.f1` requires to be gone. A cumulative F table cannot exist. Base checks stay cumulative
    and stage-independent, and `base.o3` still proves the whole S0→S3 migration chain. Full reasoning:
    `authoring/DESIGN.md` §5.
15. **D2, the empty-string backfill.** The seeded labs page has `analytics_id=''`; the exact upstream
    backfill (whereNotNull) followed by `isValidAnalyticsConfig()` (`analyticsId != null`) would emit
    `gtag/js?id=` on it. The oracle's S1 migration adds `.whereNot("analytics_id", "")`; this is the only
    deviation from tag `sw-s1` and it enforces page 1's "the labs page has no analytics and must stay that
    way". Recorded in `authoring/DESIGN.md` §2.2.
16. **Patch hunk counts are checked, not assumed.** While preparing P2 controls, the S1 patch's migration
    hunk was found to declare 25 lines but contain 27; `git apply` applied it truncated, leaving the
    migration's closing braces off. Fixed the header; `authoring/controls/check_patches.py` re-checks every
    hunk on every patch; all three stage trees rebuilt and all server JS `node --check`-clean afterwards.
17. **Verifier login: `/`, not `/login`.** Host calibration against a full S3 tree (server on the host, real
    Chromium, analytics hosts intercepted) found that Uptime Kuma 2.1.0-beta.0 has no `/login` route — it is
    a 404; an anonymous visit to `/` renders the login form. It also found that the token is written only
    after the socket login callback, so a status page opened immediately after submit renders anonymous
    (no edit button). `checks_ui.login` now opens `/`, waits for the token in localStorage or
    sessionStorage, then settles 2.5 s. Result: 35 of 36 calibration assertions pass; the 36th asserts the
    S2-only "Rybbit loads immediately on bluefin", which the S3 build correctly contradicts (consent comes
    first) and which only the S2 verifier runs. Evidence: `authoring/proof/p2-hostcal.txt`.
18. **GUI delivery coordinates are measured, not guessed.** Each stage tree was served on the host at
    1280x800 and the delivery sequence replayed with real clicks and keys
    (`authoring/controls/delivery-sim.js`): S1 Umami on the public page, S2 Rybbit on internal + Rybbit on
    public, S3 the consent checkbox. All result checks pass (request kind, id attribute, page title,
    internal Rybbit, banner and post-Accept load). The settings type control moves by 86 px once a
    non-Google provider is configured because the script-URL field appears; the scripts anchor to the
    bottom of the document after each change. Measurements, page coordinates and the one wrong coordinate
    found (the Edit button's corner, not its centre) are in `authoring/proof/p2-delivery-coordinates.txt`.
19. **S2 moves the internal page to Rybbit, not to None.** While reconciling the delivery script with the
    rendered ticket, `steps/s2/solution/after.sh` and `delivery-sim.js` were found to set Bluefin Internal
    to None, while ticket #547 says "Move Bluefin Internal to Rybbit", `s2.f2` checks exactly that, and
    `task_spec.json` already said it. The stale None wording in `DESIGN.md` and `chain.json` was corrected
    too. The S2 `after.sh` now chooses Rybbit on the internal page and fills the same site id and script URL
    as the public page, then repeats it on the public page. Host replay of the corrected sequence is part of
    the P2 evidence; the container delivery re-measures both pages before its timing is recorded.
20. **The first host run of the shipped verifier found a fatal verifier bug.** `plan._plan` built
    `h.Server(work)` and then copied the submission into `work/src`, but never told the server to build and
    serve that copy: `Server.root` stayed `work`, where there is no `run.sh`. In the image this would have
    failed `base.o1` on every stage (reward 0 for oracle and agent alike). Fixed in
    `authoring/verifier/plan.py` and all three `steps/*/tests/plan.py` copies: `server.root = root` right
    after `copy_source`. A second defect was found in `delivery-sim.js`: after moving the internal page it
    counted Rybbit requests from the previous public-page navigation too, so a correct Rybbit delivery would
    report two requests; it now counts only requests after the internal navigation. Both fixes are
    host-only-visible so far; the container oracle run re-checks them.
21. **S2's page 1 named its own causes; corrected before the P1 render.** The P0 gate had recorded that no
    page 1 names a cause, but re-reading `environment/ticket-src/render.py` showed S2 page 1 saying "the two
    reasons we found: the database refuses the new provider value, and the off choice sends the translated
    label instead of an empty value." Page 1 now only reports that saving fails and points at the two
    attachments; the causes stay on the server-log page and the socket-frame page. `P0_GATE.md` item 2
    carries the correction, and the image must be rebuilt so the rendered tickets change (the previous
    image at 03:26 local predates this edit).
22. **Where controls run, and in what order.** The host rule allows at most four containers on the whole
    host, and other builders kept five to nine running from 19:40Z on, so no container of ours could start.
    The controls therefore run twice: first a host-side pass with the shipped verifier modules unchanged
    (`/data/cuasw/cache/vhost/run_stage.py` only redirects the image's fixed paths and takes the image's
    `app` user out of the U checks, which cannot pass off-container), and then, as soon as a container slot
    is legal, an in-image pass of the same `steps/<stage>/tests/test.sh` through the reference GUI delivery
    (`authoring/work/cal-image.sh`), which is what the final Harbor runs also exercise. Mutants, the two
    no-ops and the alternative presentations are all run through the same shipped code path, so a
    host-vs-image disagreement would be a verifier bug, not a calibration difference.
23. **How-check calibration does not use the oracle's own script as the only witness.** The two S2 and two
    S3 alternative presentations (radio group, combobox, footer button, footer `span role=link`) were built
    from the stage trees by changing only the control, and the shipped verifier drives each by role and
    accessible name; each passes `s2.f3`/`s2.f4` or `s3.f6` plus the rest of its stage's checks. For
    `g1`/`g2`, two recorded-trajectory variants per stage are run through the same verifier: v1 types
    key-by-key (no `write` event) with extra exploration, v2 saves twice from two screens; S3's v1 is
    mouse-only. A trajectory that clicks nothing, or saves nothing, stays a failure.

## Measurements (P0, final tags)

| Item | Value | Evidence |
|---|---|---|
| Build | S0 22.6 s, S1 15.9 s, S2 15.2 s (clean); S3 43.6 s (lock-contended) | `/data/cuasw/cache/uk-live/verify-report.txt`, `uk-live/verify-s23.txt` |
| Startup | 2–3 s to "Listening on" | same |
| R gate | 64 tests in 11 files + 1 SQLite migration test = 65 pass, 0 fail at sw-s1, sw-s2, sw-s3, entirely offline | `uk-live/rgate-offline-all.txt`; `rgate-sw-s*.log` |
| R gate wall time | 131 / 125 / 127 s (+ ~1 s migration) under `unshare -n` | same |
| Offline build | `npm run build` rc=0 in 15 s under `unshare -n` | `uk-live/offline-proof.txt`, `offline-build.log` |
| Migrations on one S0 DB | 2025-02-17-2142, 2026-06-19-1411, 2026-06-19-1412, 2026-08-18-0000, 2026-11-02-0000 applied in order | `uk-live/report.txt` line 47 |
| S1 legacy page | Google tag still emitted after migration (backfill fix) | `uk-live/verify-report.txt` |
| S1 enum | `CHECK constraint failed: analytics_type` on `rybbit` | `uk-live/verify-report.txt` |
| S2 | `rybbit` + NULL accepted; public page emits `data-site-id="bf-9c41e2"`; None page empty | `uk-live/verify-s23.txt` |
| S3 | consent page dormant (`text/plain`, `data-uk-consent`), consent-off page active, both survive restart | `uk-live/verify-s23.txt` |

`authoring/P0_GATE.md` records the addendum-v3 §4 design gate item by item.

## P2 preparation on the host while P1 is blocked (2026-12-16 03:50)

Host containers stayed at 6–9 from 19:40Z on, so P1 cannot start one (rule: total ≤4, own ≤2). Work that
needs no container was done instead:

| Item | Result |
|---|---|
| Verifier modules | `authoring/verifier/{harness,checks_ui,checks_base,checks_f,plan,verify}.py` + `test.sh`; all byte-compiled clean; per-stage copies in `steps/s{1,2,3}/tests/` with the stage baked into `test.sh` |
| S1 migration patch | fixed empty-string backfill (D2) and a truncated hunk header; `check_patches.py` reports `patches OK` |
| Stage trees | rebuilt from `environment/workspace` + `git apply` s1..s3 in `/data/cuasw/cache/mutcheck/s{1,2,3}`; every `server/` and `db/` JS file passes `node --check` |
| Mutants | 20 (7 S1, 6 S2, 7 S3) in `authoring/controls/mutants.py`; all 20 apply exactly once and leave every touched JS file parseable; expected check ids recorded |
| Documentation | DESIGN §5 per-stage verifier decision, §5.1 d1 source, g1 stage nuance, §2.2 D2; controls README + patch checker |
| Verifier UI calibration | full S3 tree served on the host (127.0.0.1:4096) and driven by real Chromium: 35/36 assertions, the only failure the S2-only immediate-Rybbit case that S3 must contradict; two real bugs fixed (login route `/`, token-write timing). Evidence `authoring/proof/p2-hostcal.txt`; server stopped and the copy under `/data/cuasw/cache/uk-hostcal` stays only as a P2 scratch tree |
| GUI deliveries | S1, S2 and S3 after.sh written with measured 1280x800 coordinates; each stage replayed on a host-served S1/S2/S3 tree against the seeded DB and checked as a visitor: Umami with `data-website-id`, Rybbit with `data-site-id`, no internal analytics, consent gate and post-Accept load all pass (`authoring/controls/delivery-sim.js`, `authoring/proof/p2-delivery-coordinates.txt`) |
| Corrected S2 delivery (Decision 19) | S2 tree served at 127.0.0.1:4097 on the S1-delivered DB; `STAGE=s2` replay: internal page → Rybbit (one request), public page → Rybbit (one request), both SSR pages carry `data-site-id="bf-9c41e2"`, staging stays Google, labs empty; `ALL-PASS`, 2026-12-16T04:54Z. Evidence `authoring/proof/p2-delivery-s2-corrected.txt` |

### Shipped verifier on the host: S1

Driver `/data/cuasw/cache/vhost/run_stage.py s1` (host only, fixed image paths redirected; app user root).
Run finished 2026-12-15T20:42Z; log `/data/cuasw/cache/vhost/logs/hostverify-s1.log`, report
`/data/cuasw/cache/vhost/logs/s1/report.json`.

| Check | Result |
|---|---|
| base.o1 build | pass (after Decision 20's fix) |
| base.r1 R gate | pass (64 + 1 tests, offline) |
| base.d1 / base.d2 / base.o2 / base.o4 / base.o3 | pass |
| s1.f1–s1.f4 (browser) | pass |
| s1.g1 / s1.g2 / base.h1 / base.audit | pass |
| base.u1 | fail **on the host only**: `setpriv --reuid=desktop` cannot resolve a user that exists only in the image |
| base.u2 | fail **on the host only**: the image's `chgrp gui /usr/lib/chromium/chromium; chmod 750` is not applied to the host browser |

Every behavioural check the task grades passes against the real shipped modules; the two U checks are
container-only by construction (they assert the image's users and file modes) and are re-run in P1's
container. S2 and S3 host runs are queued behind the shared heavy-build lock.

### Shipped verifier on the host: S2

Driver `/data/cuasw/cache/vhost/run_stage.py s2`; log `/data/cuasw/cache/vhost/logs/hostverify-s2.log`,
report `/data/cuasw/cache/vhost/logs/s2/report.json`. Run finished 2026-12-16T04:57Z.

| Check | Result |
|---|---|
| base.o1 build | pass (prebuilt dist from the same stage tree; the locked build path is S1's and the oracle's) |
| base.r1 R gate | pass (64 + 1 tests, offline) |
| base.d1 / base.d2 / base.o2 / base.o4 / base.o3 | pass |
| s2.f1–s2.f5 (browser, incl. None saves and Rybbit through the editor) | pass |
| s2.g1 / s2.g2 / base.h1 / base.audit | pass |
| base.u1 / base.u2 | fail **on the host only**, same two image-only assertions as S1 |

Final line: `[FAIL] stage s2: rewards {"F": 1, "R": 1, "D": 1, "O": 1, "G": 1, "U": 0, "H": 1, "reward": 0};
execution_status ok; failed: base.u1, base.u2`. No behavioural failure.

### Shipped verifier on the host: S3

Driver `/data/cuasw/cache/vhost/run_stage.py s3`; log `/data/cuasw/cache/vhost/logs/hostverify-s3.log`,
report `/data/cuasw/cache/vhost/logs/s3/report.json`. Run finished 2026-12-16T05:06Z.

| Check | Result |
|---|---|
| base.o1 build (prebuilt dist) / base.r1 R gate (64 + 1) | pass |
| base.d1 / base.d2 / base.o2 / base.o4 / base.o3 | pass |
| s3.f1–s3.f7 (banner, Accept, reload, Decline, staging, preferences, restart) | pass |
| s3.g1 / s3.g2 / base.h1 / base.audit | pass |
| base.u1 / base.u2 | fail on the host only, same two image-only assertions |

Final line: `[FAIL] stage s3: rewards {"F": 1, "R": 1, "D": 1, "O": 1, "G": 1, "U": 0, "H": 1, "reward": 0};
execution_status ok; failed: base.u1, base.u2`. The three shipped verifiers are behaviourally green on the real
stage trees; the container oracle (P2) is the one that must show reward 1.

Measured P1 requirement still outstanding: none of the P1 proofs (login session, 15-min idle, restart,
isolation, legibility) can be claimed yet. No pass counts are written before their runs finish.

## Phase gate P0

| # | Item | Verdict | Evidence |
|---|---|---|---|
| 1 | Ticket page 1 = goal/rule/delivery only; causes only in attachments; attachment list names every page | pass at design level; rendered PNGs are P1 | `DESIGN.md` §4.1–4.3; tickets not rendered yet (P1) |
| 2 | Delivery values only in images, after any corrected option; QA note has no values | pass at design level | `DESIGN.md` §4, `FAIRNESS.md` §1; render + leak check in P1 |
| 3 | Legibility at 1280×800 gui.py screenshot, ≥11 px text | pending: tickets are rendered in P1 | P1 legibility capture |
| 4 | No invented APIs: every route/field/shape exists at S0 or is stated | pass | checks use the browser and S0 UI only (`DESIGN.md` §5, `FAIRNESS.md` §2, §5) |
| 5 | R gate = pristine S0 suite (+ only S0-interface upstream tests) | pass | 65/65 offline at all tags (`uk-live/rgate-offline-all.txt`); excluded suites with reasons in `task_spec.json` |
| 6 | No exact-ID checks on agent-designed things | pass | role + accessible name, case-insensitive; behaviour assertions (`FAIRNESS.md` §3) |
| 7 | Anti-bypass: final build starts on the pristine S0 fixture; delivered values absent there; origin/updated_at inside the activity window | pass at design level | o3 upgrade path; g2 `modified_date` in window; delivery values only in tickets. The fixture and the window check are built and run in P2 |
| 8 | Browser session created at start, survives 15 min idle and `appctl restart` with rebuilt bundle | pending: P1 | P1 session proof |
| 9 | Controls: oracle, global nop, previous-stage nop, ≥5 mutants/stage, ≥2 legit alternatives per how-check | pending: P2 | `DESIGN.md` §9 lists the mutant sketches |
| 10 | GUI delivery ≤25 min per stage, measured | pending: P2 | plan in `DESIGN.md` §8 |
| 11 | Harbor oracle = 1 every stage, nop = 0 | pending: P3 | — |

Items 3, 8–11 are phase-P1/P2/P3 work by construction; no P0 failure.

## Next work (ordered)

1. P1: copy `cua-base` and adapt (user app 10004, node app, gui browser pre-logged-in as maya, `appctl`,
   ticket window); Dockerfile with offline node_modules and `/opt/seed`; seed builder through the app's
   paths; ticket renderer with the three tickets; ACCESS.md; prove the session survives restart, 15 min
   idle and a rebuilt bundle; source audit and collect hooks. Re-add a source worktree under
   `/data/cuasw/cache` from the clone (tag `sw-s3` for the reference app, `sw-s0` for the task start).
2. P2: verifier (Playwright + R gate + upgrade path), stage solutions (`after.sh` via gui.py), controls,
   calibration, delivery-time measurement.
3. P3: Harbor oracle ×2, nop ×1, Chinese README, final `task.toml`, `authoring/FINAL_DONE`.

## P2 controls on the host (started 2026-12-16 05:05; runs finish before any count is written)

Host-only pre-validation of the shipped verifier (`/data/cuasw/cache/vhost/run_stage.py`, not shipped).
Each row's verdict comes from that run's own `report.json` and log, copied under `authoring/proof/`.

### Legitimate alternatives for the how-checks (≥2 per how-check)

| Candidate | What differs | Result | Evidence |
|---|---|---|---|
| `s2-radio` | The analytics control is a native radio group (`role=radiogroup`, one radio per provider, `None` = null) instead of the native select; the S2 how-checks must still choose None and Rybbit by name | radio run finished 2026-12-16T05:07Z: `s2.f1`–`s2.f5`, `s2.g1`, `s2.g2` pass; only host-only `base.u1`/`base.u2` fail | `authoring/proof/p2-alt-s2-radio.log` |
| `s2-combo` | The analytics control is a custom combobox (`button[role=combobox][aria-label="Analytics Type"]` + `ul[role=listbox]`/`li[role=option]`), the option list expanded on the page instead of a menu | combo run finished 2026-12-16T05:10Z: `s2.f1`–`s2.f5`, `s2.g1`, `s2.g2` pass; only `base.u1`/`base.u2` fail | `authoring/proof/p2-alt-s2-combo.log`, `authoring/proof/control-alt-s2-combo.json` |
| `s3-button` | The footer "Cookie preferences" is a `<button>` instead of a link | button run finished 2026-12-16T05:19Z: `s3.f1`–`s3.f7`, `s3.g1`, `s3.g2` pass; only `base.u1`/`base.u2` fail | `authoring/proof/p2-alt-s3-button.log`, `authoring/proof/control-alt-s3-button.json` |
| `s3-spanlink` | The footer control is `<span role="link" tabindex="0">` with Enter-key handling | span-link run finished 2026-12-16T05:22Z: `s3.f1`–`s3.f7`, `s3.g1`, `s3.g2` pass; only `base.u1`/`base.u2` fail | `authoring/proof/p2-alt-s3-spanlink.log`, `authoring/proof/control-alt-s3-spanlink.json` |
| `g-v1` / `g-v2` (each stage) | Two different real trajectories recorded in the handover: v1 types key-by-key (`press` events, no `write`) and explores more; v2 saves twice from two screens; S3's v1 is mouse-only and v2 adds keyboard | queued behind the alternative runs | `authoring/proof/control-g-*.json` |

### Control sweep results (only finished runs are written; 2026-12-16 05:35Z snapshot)

The host sweeps run three at a time (`mutant-sweep`, `g-alt-sweep`, `nop-sweep`), each through
`/data/cuasw/cache/vhost/run_stage.py`. `base.u1`/`base.u2` are image-only checks on every host run and are
expected to fail there; they are not counted as a control failure.

| Run | Expected | Report says | Verdict |
|---|---|---|---|
| `g-s2-v1` | all s2 F/G/H checks pass; reward 0 only because host u1/u2 fail | `s2.f1`–`s2.f5`, `s2.g1`, `s2.g2`, `base.h1`, `base.audit` pass; failed: `base.u1`, `base.u2` | pass |
| `g-s2-v2` | same | same: all stage checks pass; only `base.u1`/`base.u2` fail | pass |
| `g-s3-v1` | all s3 F/G/H checks pass | `s3.f1`–`s3.f7`, `s3.g1`, `s3.g2` pass; only `base.u1`/`base.u2` fail | pass |
| `g-s3-v2` | same | same: all stage checks pass; only `base.u1`/`base.u2` fail | pass |
| `g-s1-v1` | same for s1 | first run failed `base.audit` (only 1 live watcher at collect) — a defect in `make_handover_alt.py`, fixed to record `start`(0) → `watch`(2) → `collect`(2, alive). Rerun (`/data/cuasw/cache/vhost/logs/g-s1-v1.log`, 2026-12-15T22:46Z): every stage check passes (F=1, G=1, H=1); only the host-only `base.u1`/`base.u2` fail | pass after the generator fix |
| `g-s1-v2` | same for s1 | first run killed by my own `pkill` (rc=143) before finishing — invalid. Rerun: every stage check passes (F=1, G=1, H=1); only the host-only `base.u1`/`base.u2` fail | pass |
| `g-s1-v3` | the wrong-first-attempt-then-fix route for s1; all stage checks pass | `s1.f1`–`s1.f4`, `s1.g1`, `s1.g2`, `base.h1`, `base.audit` pass; only `base.u1`/`base.u2` fail | pass |
| `g-s2-v3` | same for s2 (wrong first attempt, then the fix) | all `s2.f*`, `s2.g1`, `s2.g2`, `base.h1`, `base.audit` pass; only `base.u1`/`base.u2` fail | pass |
| `g-s3-v3` | same for s3 (wrong first attempt, then the fix) | all `s3.f1`–`s3.f7`, `s3.g1`, `s3.g2`, `base.h1`, `base.audit` pass; only `base.u1`/`base.u2` fail | pass |
| `s1-m1-empty-backfill` | `s1.f4` fails | `base.o3` fails ("bluefin-labs now carries googletagmanager.com"), `s1.f4` passes | expected checks not observable on the host; corrected in the in-image pass (Decision 24) |
| `s1-m2-no-backfill` | `s1.f2`, `s1.f3` fail | every F check passes; `base.o3` fails ("upgrade: /status/bluefin no longer loads its seeded Google tag G-8K2QX7M4") — the mutant's migration runs only on a database that has not recorded it yet; plus the host-only `base.u1`/`base.u2` | not observable on the host (Decision 29); the in-image run on the fresh chain is the calibration of record |
| `s1-m6-labs-falls-through` | `s1.f4` fails | the sweep's 21:33Z run passed every F check because it still used the pre-fix `mutate.py`, which dropped the mutant's second edit to `analytics.js` (`isValidAnalyticsConfig` stayed `false`, so the tag was never injected). Re-run on the same tree with the fixed script (`authoring/proof/p2-mut-s1-m6-rerun.log`, 2026-12-15T23:06Z, report `authoring/proof/control-mut-s1-m6-labs-falls-through.json`): `s1.f4` fails ("the labs page (which had no analytics) requested https://www.googletagmanager.com/gtag/js?id=G-8K2QX7M4"), `base.o4` repeats it after the restart, `base.o3` fails ("upgrade: /status/bluefin-labs ... now carries googletagmanager.com"); reward 0; plus the host-only `base.u1`/`base.u2` | pass (Decision 28) |
| `s1-m2-no-backfill` | `s1.f2`, `s1.f3` fail | killed by my own `pkill` (rc=143) after `base.o1` | invalid run; rerun queued |
| `s1-m3-umami-no-website-id` | `s1.f1` fails | `s1.f1` fails (+ `base.o4`); reward 0 | pass |
| `s1-m4-umami-wrong-url` | `s1.f1` fails | `s1.f1` fails (+ `base.o4`); reward 0 | pass |
| `n-s1-global` | reward 0; S1 F and G fail | `s1.f1`, `s1.g1`, `s1.g2`, `base.o4` fail; F=0, G=0 | pass |
| `n-s2-global` | reward 0; S2 F checks fail | `s2.f1`–`s2.f4` fail, `s2.g1` fails, `base.o4` fails; F=0 | pass |
| `s2-m1-no-none-option` | `s2.f3` fails | `s2.f3` fails (+ `base.o4`); reward 0 | pass |
| `n-s2-prev` | reward 0; S2 F fails; base checks pass | `s2.f1`, `s2.f2`, `s2.f4`, `base.o4`, `s2.g1`, `s2.g2` fail; H passes; reward 0 | pass |
| `n-s3-prev` | reward 0; S3 F fails; base checks pass | `s3.f1`–`s3.f4`, `s3.f6`, `s3.f7`, `base.o4`, `s3.g2` fail; `s3.f5` (staging not gated) passes; H passes; reward 0 | pass |
| `s2-m2-enum-check-kept` | `s2.f4` fails | every F check passes; only host-only `base.u1`/`base.u2` fail | not observable on the host (a migration mutation over an already-migrated handover DB); the in-image run is the calibration of record |
| `s2-m3-rybbit-no-site-id` | `s2.f1`, `s2.f2` fail | `s2.f1`, `s2.f2`, `s2.f4` fail (+ `base.o4`); reward 0 | pass |
| `s2-m4-staging-changed` | `s2.f5` fails | every F check passes; `base.o3` fails (the new migration moved staging on the pristine-seed upgrade); reward 0 | not observable on the host (Decision 29: knex aborts pending migrations on the final-schema handover DB); the in-image run is the calibration of record |
| `s2-m5-internal-not-moved` | `s2.f2` fails | `s2.f2` and `base.o4` fail; reward 0 | pass |
| `s2-m6-hardcoded-rybbit` | `base.audit` fails | every stage check passes; only host-only `base.u1`/`base.u2` fail | not observable on the host (Decision 27: the host reuses the P0 delivery's audit recording, made before the mutant); the in-image run is the calibration of record |
| `s3-m1-tags-not-deferred` | `s3.f1` fails | `s3.f1`, `s3.f4`, `s3.f6`, `s3.f7` and `base.o4` fail; reward 0 | pass |
| `s3-m2-no-banner` | `s3.f1` fails | `s3.f1`–`s3.f4`, `s3.f6`, `s3.f7` and `base.o4` fail; `s3.f5` passes (staging is not gated); reward 0 | pass |
| `s3-m3-accept-does-nothing` | `s3.f2` fails | `s3.f2`, `s3.f3`, `s3.f6` and `base.o4` fail; reward 0 | pass |
| `s3-m4-decline-not-stored` | `s3.f4` fails | `s3.f4`, `s3.f6` and `base.o4` fail; reward 0 | pass |
| `s3-m5-consent-on-staging` | `s3.f5` fails | `s3.f5` fails ("a consent banner appeared on the staging page (the 09:41 correction says it must not)") and `base.o4` fails the same check after the restart; reward 0; the only other failures are the host-only `base.u1`/`base.u2` (`setpriv: failed to parse reuid: 'desktop'` — the host run has no image users; Decision 27) | pass |
| `s3-m6-no-preferences-link` | `s3.f6` fails | `s3.f6` fails ("the footer has no 'Cookie preferences' link or button after a choice") and `base.o4` repeats it after the restart; reward 0; plus the host-only `base.u1`/`base.u2` | pass |
| `s3-m7-marker-type-copied` | `s3.f2`, `s3.f3` fail | `s3.f2` ("after Accept the page made no analytics request that ran"), `s3.f3` and `s3.f6` fail, `base.o4` repeats all three after the restart; reward 0; plus the host-only `base.u1`/`base.u2` | pass |

In flight at the snapshot: `s1-m5-hardcoded-values` (mutant sweep), `g-s3-v1` (trajectory sweep),
`n-s3-global` (nop sweep); `n-s2-prev`, `n-s3-prev`, the remaining s1/s2/s3 mutants, and the `g-s1-v1`/
`g-s1-v2` reruns follow in their own queues.

Later finished: `s1-m5-hardcoded-values` (expected `base.audit`) — every behaviour dimension passed and only
the host-only `base.u1`/`base.u2` failed. This is another calibration artifact, not a missing check: the host
handover's `source-audit.jsonl` was recorded during the P0 delivery, before the mutant was applied, so it
cannot contain the flag the in-image recorder raises when it watches the mutant source being written (see
Decision 27).

### Decisions after the first host runs

24. **Migration mutants are calibrated in the image, not on the host.** A host calibration reuses the
    oracle's already-migrated handover database, so editing a migration file changes nothing the browser
    sees; `s1-m1` demonstrates this (`base.o3` fails instead of the declared `s1.f4`). The declared
    checks stay as they are — they are what a real agent's database produces. `cal-image.sh` therefore
    puts the step's *incoming* database in place (seed for S1, the S1 delivery for S2, the S2 delivery
    for S3) before `appctl restart`, so the cumulative stage migrations run under the mutant code, which
    is also the real sequential flow.
25. **No-op handovers are generated per run (host-only).** Reusing a stage handover for a no-op made the
    H and audit checks fail for the wrong reason (wrong step name, no watch record). `make_handover_nop.py`
    writes the honest do-nothing handover for that step: the database that survives the step, an
    exploration-click log, and a `start`/`watch`/`collect` audit with two live watchers.
26. **Trajectory variants use synthetic action logs over the real delivered database.** They exist to show
    the G checks accept more than one route; the database and pages they accompany are still the measured
    P0 deliveries, and only G/audit read the action records. `g-s1-v1`'s audit failure was a defect in the
    generator (one watcher, no watch record), fixed before the reruns.

The container preconditions for P1 are still not met (other builders hold 8–10 containers against the
addendum's total of 4; load 5.5–16, RAM 53G, docker 81G, root 7G). The 4-hour poller was stopped by the
harness time limit at 21:31Z, after logging one line a minute since 19:30Z; it was not restarted as such.
A bounded background wait now exits the moment the container count drops to 3, which is the addendum's
"wait and poll, up to 4 hours" condition.

27. **Audit mutants are calibrated in the image for the same reason as migration mutants.** The source
    audit is a recording made while the agent works. A host run reuses the recording from the P0 delivery
    and applies the mutant afterwards, so an edit that hard-codes the ticket values cannot appear in it
    (`s1-m5` passed every check on the host). In the image, `step-start.sh` starts the recorder before the
    mutant tree is laid down, the delivery runs, and `collect-handover.py` writes the audit after the
    window — which is the real order. The in-image pass is therefore the calibration of record for
    `base.audit` mutants; the host rows for `s1-m5`/`s2-m6` are recorded as "not observable on the host".

28. **`mutate.py` applied multi-edit mutants incorrectly; fixed and `s1-m6` rerun.** Each edit was
    computed from the original file text, so a second edit to the same file overwrote the first. Only
    `s1-m6-labs-falls-through` has two edits to one file (both `server/analytics/analytics.js`); on the
    host its first edit was dropped, `getAnalyticsScript` still returned null for the labs page, and the
    mutant passed every check instead of failing `s1.f4`. `mutate.py` now makes edits to the same file
    cumulative, and the corrected mutant was re-evaluated directly (`getAnalyticsScript({analyticsType:
    null})` returns the Google tag). The sweep's verifier run at 21:33Z still used the pre-fix script
    (report `control-mut-s1-m6...json` then showed every F check passing); a corrected host verifier run
    on the same tree at 23:06Z fails `s1.f4`, `base.o4` and `base.o3` (`p2-mut-s1-m6-rerun.log`, proof
    copied over the stale report). The in-image runs use the fixed script.

29. **The host collection databases are all at the final (S3) schema, so the host cannot observe any
    migration mutant — not even a brand-new migration file.** All four host databases (`dbs/s1`,
    `dbs/s2`, `source/s2/handover`, `source/s3/handover`) contain the S3 migration
    `2026-11-02-0000-add-analytics-consent.js` in `knex_migrations`, because P0 ran the chain on one
    instance and the per-stage handovers were collected from it. Starting the S2 tree on such a
    database makes knex log "The migration directory is corrupt, the following files are missing:
    2026-11-02-0000-add-analytics-consent.js" and abort `migrate.latest`; no pending migration runs.
    `s2-m4-staging-changed` (a *new* migration that moves the staging page to Rybbit) therefore passed
    `s2.f5` on the host while `base.o3` — which installs the pristine S0 seed and can migrate — failed
    on the same mutation. The same defect would have hit the in-image pass, because its s2/s3 incoming
    databases were copied from those host files. `cal-image.sh` now builds them in the image: the s1
    oracle starts from `/opt/seed`, its collected database becomes `fresh-s1.db`, s2 starts there and
    leaves `fresh-s2.db`, s3 starts from `fresh-s2.db` — the exact DB the next step's agent inherits in
    Harbor. A run whose incoming database is missing stops with `CHAIN-MISSING` instead of silently
    using a host artifact. Host `s2-m4` is recorded as not observable, like the other migration mutants;
    the in-image row (run on the fresh chain) is the calibration of record. The host *oracle* rows also
    ran on those final-schema databases (they passed — migrations are additive and the stage code
    ignores later columns — but they are not the state a real step starts from); the in-image oracles on
    the fresh chain are the authoritative oracle evidence.

30. **The 4-hour host wait ended without a slot; `authoring/BLOCKED.md` written (addendum v3 §1).** The
    total-of-4 rule was violated continuously from 19:13Z (`/data/cuasw/cache/p1-host-poll.log`) to the
    4-hour check at 23:13:53Z: `docker ps -q | wc -l` = 8, every container another builder's, mine 0. The
    other four conditions held throughout (load 4–17, RAM 45–54G, `/var/lib/docker` 67–85G, `/` 6.3–7G).
    Nothing left can run without a container: P1's session proof, P2's in-image control table (35
    scenarios) and P3's Harbor trials each start one. `BLOCKED.md` records what, why, what was tried and
    four options; the default when a slot appears is `p1-start.sh` → `p1-run.sh` →
    `cal-image-all.sh <container>` in that one container. This is a host-priority stop, not a task defect.
    **Superseded 2026-12-16 by the operator (Decision 31): the BLOCKED file is retired.**

31. **The operator removed the total-container rule; P1 resumed under the new four-number rule.** The
    operator confirmed the facts in `BLOCKED.md` and confirmed the rule itself was the mistake: the host
    count can never drop while other builders run. Addendum v3 §2 now says: start containers when load
    < 24, at least 20G RAM is available, `/data` (the Docker root) has at least 40G free and `/` at least
    5G free; keep to at most 2 of my own containers and one heavy build under the flock; never write
    `BLOCKED.md` for a container count. `authoring/BLOCKED.md` was renamed `BLOCKED.md.host-rule` by the
    operator and is kept as retired evidence, not a live block. `authoring/work/p1-start.sh` was changed
    to check exactly those four numbers plus my own-container count (it no longer reads the host total or
    the old 60G/6G thresholds); it prints the numbers it saw on every start. At 2026-12-16T00:05Z the
    check passed (load 8.35, RAM 50G, `/data` 62G, `/` 7G, mine 0) and `cuagui-uk-p1` reached READY in
    62s; `p1-run.sh` is running in it. One container at a time is kept for the rest of the build.

32. **P1 found a real image defect: `/home/gui/.config` was root-owned, so the desktop browser never
    started.** The first P1 run (`authoring/proof/p1/p1-run.log`, 23:25–23:42Z) showed `gui windows` with
    only the ticket window, a 3 KB (blank) start screenshot, no `Chromium` window, and the reference
    delivery failing (`rc=1`, `dist changed: NO`) because `after.sh` waits for the browser to come to the
    front. Inside the container, Chromium was crash-looping: `chrome_crashpad_handler: --database is
    required` then `Trace/breakpoint trap` every 2 s (`/var/log/cua/session.log`). Diagnosis, all
    recorded in this order: the same binary renders under `--security-opt seccomp=unconfined` and under
    the default profile as root/`HOME=/root`; it crashes as user `gui` with `HOME=/home/gui` and renders
    as `gui` with `HOME=/tmp`. Cause: the seed step runs as root and created `/home/gui/.config`
    `root:root 0700` (only the profile subdirectory was chowned), so Chromium could not traverse its own
    config dir to create the crashpad database and aborted at startup. Fixes: the image build now does
    `chown -R gui:gui /home/gui/.config && chmod 700` right after `run_seed.sh` (Dockerfile), and the
    entrypoint re-asserts it at boot as defence in depth. The image was rebuilt from the fixed Dockerfile
    (old digest `e775324f1c85`, new digest `4c12a0ce7764`, 7.25 GB, built 00:23Z under the heavy-build
    flock; build log `authoring/proof/build-fix.log`). Verified in the new image: `/home/gui/.config` is
    `gui:gui` and the entrypoint contains the boot-time chown. P1 was rerun on it at 00:29Z: `gui windows`
    shows `* Uptime Kuma [app: Chromium]`, the start screenshot is a real 105 KB browser frame, and the
    session log has no crashpad line. The failed run's evidence is
    kept: it is the proof that P1 exercised the shipped desktop rather than assuming it. This is a task
    defect caught before delivery, not a host problem.

33. **The reference S1 delivery was clicking into empty space: the host coordinate file and the wheel
    scroll do not hold in the image; the delivery is now keyboard-driven and was re-proven on a fresh
    database.** The P1 rerun (log `authoring/proof/p1/p1-run.log`, 01:06Z) reported `delivery rc=0
    seconds=126` and a changed built-bundle hash, but the database still said `bluefin|google|` — no
    save had happened. Cause, found by comparing the screenshots with the database and then driving the
    form by hand: `environment/proof/p2-delivery-coordinates.txt` was measured on the host against a
    Playwright page, not inside the task image, and its "the wheel scrolls the status-page form" premise
    is false in the shipped window — XTest wheel events are ignored by that form. The old `after.sh`
    clicked where the fields would be after a scroll (y 383/469) and saved at (60,766); all three clicks
    landed on nothing, so the run could "succeed" without editing anything. The real in-image route,
    measured at 1280×800 and recorded in `authoring/proof/p1/p1-delivery-coordinates.txt`, is
    (278,114) "Go to Dashboard" badge / blank page background → (892,34) navbar "Status Pages" →
    (700,252) "Bluefin" card → (116,114) "Edit Status Page"; the form is then driven by the keyboard:
    click the Slug field at (170,73), TAB 11 times to Analytics Type, press `u` (Umami), TAB to
    Analytics ID, `ctrl a` then write the id, TAB to Script URL, `ctrl a` then write the URL, and click
    Save at (56,754) (its centre, fixed at the bottom of the sidebar). `steps/s1/solution/after.sh` is
    rewritten to exactly this route, with the reasons in its header. `p1-run.sh` also lost its ctrl+L
    navigation: the window is Chromium `--app`, there is no address bar, so the post-delivery "still
    logged in" page is reached with the "Go to Dashboard" badge that the file now clicks. Validation on
    a freshly started container: full `solve.sh` (copy the stage tree, `appctl restart` rebuild,
    `after.sh`) exited 0 in 98 s, and the database then held
    `bluefin|umami|b7e2f4a1-9c3d-4e58-8a21-6f0d5b93c47e|https://analytics.bluefin.dev/script.js`; the
    final screen is the public Bluefin status page (dry-run log
    `authoring/proof/p1/p1-dry-solve.log`, screenshot `authoring/proof/p1/p1-dry-after-delivery.png`).
    The host coordinate file stays as
    the record of what was superseded; `steps/s2/solution/after.sh` and `steps/s3/solution/after.sh`
    still use the old route and must be rewritten the same way (TAB order for the internal page, and
    TAB-to-checkbox for S3) before P2's in-image table. One host-side mistake while diagnosing is worth
    recording so it is not repeated: copying `/opt/seed/kuma.db` over the live database (without
    `appctl stop`) left the cookie in the browser profile pointing at a token the copied database did
    not contain, and the app showed its login page — an artifact of the diagnosis, not a task defect;
    `cal-image.sh` already stops the app before swapping databases, and the shipped session is intact
    on every normal start (`authoring/proof/p1/p1-fresh-start.png` shows the dashboard).

### In-image control table (authoritative; queued behind the P1 container)

`authoring/work/cal-image-all.sh <container>` runs every control inside the task image, sequentially,
resumable. The incoming database of each stage is the previous stage's own collected delivery database,
harvested in the image from a pristine-seed start (Decision 29) — never a host file. New since the host
sweep: `stale-s2`/`stale-s3` (the step's delivery with the previous
stage's handover left in place; intended dimension H, addendum v3 §3.5) and `galt-<stage>-v1`/`
galt-<stage>-v3` (the real in-image delivery with the recorded GUI log replaced by an alternative route,
including the wrong-first-attempt-then-fix v3; intended dimension G). The four `alt-*` runs replace the
workspace with the alternative implementation and run the shipped verifier on it. The driver truncates
the per-container audit and GUI logs before each scenario so records cannot leak between runs. Nothing
in this table is recorded as a result until its own `reward.json` exists. The `s3` oracle also runs
`authoring/controls/banner_probe.py` against the delivered app on 3001 (fresh browser context, third-party
requests aborted) to fill the consent-banner reaction time left unmeasured in FAIRNESS §7.

## Phase gate P1 (2026-12-16 01:44Z, after a finished run)

Run: `authoring/proof/p1/p1-run.log`, container `cuagui-uk-p1` from `cuagui-uptimekuma-001:dev`
(digest `4c12a0ce7764`), one container, exit 0. Nothing below is inferred: each line names the file the
number came from.

| # | Item | Verdict | Evidence |
|---|---|---|---|
| 1 | Ticket page 1 = goal/rule/delivery only; causes only in attachments; the attachment list names every page | pass | `p1-3-ticket-s1-p1.png`: page 1 has the request, the two rules (internal Google tags stay; the Labs page has no analytics) and "Attachments" listing pages 2–4; no website id or script URL on page 1. Pages 2–4 are `p1-4`…`p1-5` in the same run. |
| 2 | Delivery values only in images, after any corrected option; no values in the agent's reach | pass | Page 3 (`p1-5`) is the Umami settings screenshot carrying the website id and script URL; page 1 has none. As `desktop`, `/opt/verifier/values.json` and `/opt/seed` are denied and `/opt/cua-ref/tickets` is unreadable (`p1-isolation.txt`). The S0 workspace tree contains none of the eight delivery values (`grep` over `environment/workspace` = no hits). |
| 3 | Legibility at 1280×800 gui.py screenshot, text ≥11 px | pass | Ticket pages render 1280×800 at 1:1 (`feh --scale-down`, decorated-free maximised window) and the smallest CSS size on any ticket page is 15 px (body 16–19 px). Measured on `p1-3` itself: body text ink rows are 14, 14, 18 and 18 px high, heading ink 16 px — ≥11 px with no scaling. |
| 4 | No invented APIs | pass (carried, unchanged) | Verifier drives the browser and the S0 UI only (`FAIRNESS.md` §2, §5); no test code touched by P1. |
| 5 | R = pristine S0 tests | pass at P0; in-image R in P2 | 65/65 offline at every tag (`uk-live/rgate-offline-all.txt`); the shipped verifier reruns R on every P2 control (its first row is the R result). |
| 6 | No exact-ID checks on agent-designed things | pass (carried) | Role/name and behaviour assertions (`FAIRNESS.md` §3); unchanged in P1. |
| 7 | Anti-bypass: final build starts on the pristine S0 fixture, delivered values absent there, origin/updated_at inside the activity window | pass at design level; fixture run in P2 | `DESIGN.md` §9, `FAIRNESS.md` §1; the o3 fixture and window check are verifier code exercised by every P2 oracle/mutant run. |
| 8 | Browser session created at start, survives 15 min idle and `appctl restart` with a rebuilt bundle | pass | `p1-1-session-at-start.png`: logged-in dashboard (Maya's avatar, Dashboard pill) at container start, no login performed. `p1-2-after-15min-idle.png` (01:41:56Z, 900 s with no GUI input): same dashboard, still logged in. Delivery through the GUI after the idle: `delivery rc=0 seconds=97` (includes the rebuild), database then `bluefin|umami|b7e2f4a1-…|https://analytics.bluefin.dev/script.js`; built bundle hash `f64985dd…` → `44b25a58…` (changed). After the restart the app logged `Successfully logged in user maya` at 01:43:50Z (`p1-isolation.txt`, app-log probe), and `p1-7-dashboard-after-reload.png` / `p1-8-dashboard-after-hard-reload.png` show the authenticated status-page admin list (the page the badge's `/manage-status-page` link opens) after a click-through and after Ctrl+R. |
| 9 | Controls (oracle, nops, ≥5 mutants/stage, ≥2 legit alternatives per how-check) | P2 | in-image table, `authoring/work/cal-image-all.sh` |
| 10 | GUI delivery ≤25 min/stage, measured | P1 one stage; P2 all three | S1 GUI part of the reference delivery finished in the 97 s above (including the stage rebuild); the three stage numbers come from the P2 oracle rows (`delivery-$stage.log`). |
| 11 | Harbor oracle = 1 every stage, nop = 0 | P3 | — |

P1 evidence beyond the table: `p1-isolation.txt` — agent has no sudo, cannot open the gui or ref homes, the
tickets, `/opt/seed`, the app state, the verifier venv/values/secrets, or run Chromium (root:gui 0750);
the workspace `node_modules` is read-only; the audit process is alive with 2 watchers and its log ends with
the collect event. `handover-meta.json` — step s1, database 286720 bytes integrity ok, 39 GUI actions,
source audit 6516 bytes, app/build logs hashed, workspace git head and the four run files hashed. The
"edit after 15 min idle" is the same delivery as row 8, so the idle and the save are one uninterrupted
session.

P1 is closed. The stage deliveries' route change (Decision 33) is proven for S1; S2/S3 still have to be
measured in the image (their after.sh was rewritten to the same keyboard route) before the P2 table starts.

## Decision 34 — the control table's build takes the host-wide lock; the table runs twice

The in-image control table (`authoring/work/cal-image-all.sh`) runs 40 scenarios back to back in one
container. Each scenario's `appctl restart` is a full frontend build, so `cal-image.sh` now runs that one
command under `flock /data/cuasw/cache/heavy-build.lock` (`restart_with_db`, line 83): the lock is held
for the build and health wait only and is released before the GUI delivery and the tests, so other
builders are not blocked for the length of a scenario. The delivery and test phases do not build.

`FINAL_DONE` requires the full control table run twice. Pass 1 writes `authoring/proof/cal-image/`; when
it finishes, that directory is moved to `authoring/proof/cal-image-run1/` and the same script runs again
into a fresh `cal-image/`. The container's `/opt/cal` (steps, controls, stale handovers, alternatives,
galt logs) and the chained databases `fresh-s1.db`/`fresh-s2.db` are kept across passes: they are inputs,
not results, and the second pass must see exactly the same inputs as the first. Each pass is resumable
from its own `reward.json` files.

## Decision 35 — the table restores the entrypoint's services after every verifier run

The shipped verifier deliberately stops what the entrypoint started before it runs
(`harness.stop_entrypoint_services`: `pkill` of `/opt/cua/session.sh` and `/opt/cua/appctl.py`, the
Chromium profile and `node server/server.js`, so port 3001 is free for its own instance). In Harbor this
is harmless: `task.toml` sets `[verifier] environment_mode = "separate"`, so the verifier runs in its own
container on the collected artifacts and the agent's container keeps its app and its browser. This
in-image table, however, runs the verifier **inside** the task container, so after each scenario's tests
the supervisor (root) and the browser session (gui) are gone. That is what killed them at 02:23 and
02:28 (the two zombies, exit status 15) and again at 02:46, not an appctl defect.

It broke the first s2-oracle row: the delivery ran with no browser window (`delivery rc=1 seconds=11`,
and the two recorded clicks were only the `to_list` ones), so the row's reward 0
(`s2.f1`, `s2.f2`, `s2.f4`, `base.o4`, `s2.g1`, `s2.g2`) says nothing about the verifier. That row was
deleted and is being rerun; `s1-oracle` stands (`delivery rc=0 seconds=17` before the next verifier killed
the services).

`cal-image.sh` now has two guards:
* `ensure_supervisor` (before `reset_ws`): probes with `timeout 15 appctl status` — the honest test,
  because a `pgrep -f` probe matches its own shell command line — and starts
  `/usr/bin/python3 /opt/cua/appctl.py --serve` when the socket answers nothing, waiting until it answers.
  It runs before the database swap so an app left over from the previous scenario cannot hold the file
  when `restart_with_db` copies over it.
* `ensure_session` (before every delivery): looks for the `[app: Chromium]` window through `gui.py`, and
  starts `session.sh` as `gui` (the entrypoint's own `setpriv` line) when the verifier took it away; it
  waits for the window, so `front` in `common.sh` no longer races the session.

Both guards are calibration infrastructure only: nothing in `environment/` or `steps/` changed, and the
image stays `cuagui-uptimekuma-001:dev` (digest 4c12a0ce7764).

## Decision 36 — the s2 oracle passes once the delivery has a window; no verifier or solution change

The s2-oracle rerun with the two guards finished clean: `delivery rc=0 seconds=29`, `scenario
seconds=76`, verifier `reward 1` with 18/18 checks passed (`authoring/proof/cal-image/s2-oracle/`).
`check.txt` ends `[PASS] s2.g1`, `[PASS] s2.g2`, `[PASS] base.o3`, 7/7 dimension rewards 1. That settles
the open question from the invalid row: the earlier `data-website-id` vs `data-site-id` mismatch in
`s2.f4` was an artifact of the window-less delivery (the editor never changed the type, so the stored
umami template rendered the new Rybbit URL), not a mismatch between the check and the reference. The
reference's settings save does write `rybbit` and `steps/s2/tests/checks_f.py:208` passes on it unchanged
— nothing in `steps/` or `environment/` had to move for this, only the calibration guards.

The rerun also harvested `/opt/cal/dbs/fresh-s2.db` (286720 bytes) from the delivery's own collected
database, so s3 now has its real incoming state, and the full table (all 40 rows) was restarted from
s3-oracle onward; the completed s1/s2 oracle dirs are skipped by their existing `reward.json`.

## Decision 37 — the four alt-image rows failed from two calibration-rig defects, not from the alternatives

All four `altimg` rows (s2-radio, s2-combo, s3-button, s3-spanlink) first came back `reward 0` with the
same two failures while every F and G check passed: `base.u1 :: the workspace is not owned by desktop`
and `base.o3 :: upgrade: /status/bluefin no longer loads its seeded Google tag G-8K2QX7M4`. Identical
failures across four differently styled implementations pointed at the rig, and both were in
`authoring/work/cal-image.sh`:

* `prepare()` built the alternative tars with `--exclude=./db`. `db/` is not app data: it holds
  `db/knex_migrations/`, the directory the app migrates from. The excluded tree therefore left the S0
  migration set in place, so `check_o3` (pristine S0 seed + restart) found no pending migrations, the
  seeded `google_analytics_tag_id` was never converted, and no Google tag rendered. The stage's F checks
  still passed because they run on the incoming database, which the reference oracle had already
  migrated. Fixed by excluding only the stale `./db/kuma.db` and keeping the rest of `db/`.
* The `altimg` branch extracted the tar as root; the archive's `.` member restores the directory's own
  archived owner, so `/home/desktop/workspace` itself ended up root-owned while its entries were chowned.
  `check_u1` probes the workspace root. Fixed with an explicit `chown desktop:desktop` on the workspace
  before the recursive chown of its entries.

Both are calibration infrastructure only; `steps/` and `environment/` did not change, and the image stays
`cuagui-uptimekuma-001:dev` (digest 4c12a0ce7764). With the two fixes the four rows were rerun and all
four are `reward 1` with no failed check: `authoring/proof/cal-image/alt-s2-radio/check.txt`,
`alt-s2-combo/`, `alt-s3-button/`, `alt-s3-spanlink/` (each ends `[PASS] stage s? ... "reward": 1`).

## Decision 38 — P2 pass 1 of the in-image table: 40/40 rows match their expectations

The first full pass finished (`authoring/proof/cal-image/cal-image-all.log`, `... done 2026-12-16T08:37:13Z`):
3 oracles reward 1 with no failure; 3 global nops and 2 previous-stage nops reward 0 with exactly the
allowed failure shape (F fails, `base.o4` repeats it, `base.h1` empty handover GUI log, the stage's own
`g1/g2`; R, D and U stay 1); 20 mutants reward 0 with every declared check failing; 6 G alternatives and
4 alt-image implementations reward 1; `stale-s2`/`stale-s3` reward 0 with `base.h1` failing.
`python3 authoring/work/cal-image-verify.py authoring/proof/cal-image` prints "all scenarios match their
expectations" (exit 0). Two expectations-script bugs were found and fixed on the way (`stage_of` read the
first token, so `nop-s1` was looked up as `nop.f1`; and the nop shape had to allow the `g1/g2`/`h1`
failures a window-less step must produce). The script itself asserts nothing the verifier does not print.

Ticket windows at 1280x800, captured inside the container after the step's own `step-start` hook:
`authoring/proof/p2-tickets/ticket-s2-p1..p5.png` and `ticket-s3-p1..p4.png` (recipe
`authoring/work/p2-tickets.sh`; log in the same directory). Page 1 of each is goal + attachments and names
every later page; s2's values (Rybbit URL and site id) appear only on page 2's screenshot; s3's banner,
correction and QA pages carry no delivery value. At 1280x800 every value and every caption is legible
(the 640 px copies were checked once).

The second full pass is started now against the unchanged image; the first pass is kept as
`authoring/proof/cal-image-run1`.

## Phase gate P2 (2026-12-17 02:10Z, after two finished full passes of the in-image table)

Image `cuagui-uptimekuma-001:dev` (digest `4c12a0ce7764`, 7.25 GB, unchanged since P1). The table ran twice,
sequentially, inside one container from that image: pass 1 in `authoring/proof/cal-image-run1/` (finished
`2026-12-16T08:37:13Z`) and pass 2 in `authoring/proof/cal-image/` (finished `2026-12-16T16:58:44Z`). Each
pass is 40 rows. `python3 authoring/work/cal-image-verify.py authoring/proof/cal-image-run1
authoring/proof/cal-image` prints "all scenarios match their expectations" (exit 0) for both directories;
the expectations it encodes are the declared ones in `authoring/controls/mutants.py` and the nop/oracle/
alternative shapes of `authoring/controls/README` semantics, not numbers typed by hand.

| # | Item | Verdict | Evidence |
|---|---|---|---|
| 1 | Ticket page 1 = goal/rule/delivery only, causes only in attachments, attachment list names every page | pass | s1: `authoring/proof/p1/p1-3-ticket-s1-p1.png` (P1). s2: `authoring/proof/p2-tickets/ticket-s2-p1.png` — "Rybbit, and make None stick", the rules (Internal to Rybbit, public page Umami→Rybbit, Labs none, Staging not in this ticket) and "Attachments: page 2 … page 5". s3: `ticket-s3-p1.png` — consent rules, "See my correction in this thread", "Attachments: page 2 … page 4". The causes (the SQLite CHECK, the "None" label going over the wire, the 09:41 correction) appear only on attachment pages (`ticket-s2-p3/p4.png`, `ticket-s3-p3.png`). |
| 2 | Values only in images; QA note not leaking them; attachments as images | pass | s2's Rybbit URL `https://rbbt.bluefin.dev/api/script.js` and site id `bf-9c41e2` exist only inside the page-2 screenshot (`ticket-s2-p2.png`); `environment/ticket-src/render.py` contains no delivery value (grep over its text: no `rbbt`, no id, no `analytics.bluefin`, no Google id), the values live in `capture_tickets.py`, which only draws the PNGs. s1's Umami values are likewise only in `p1-5-ticket-s1-p3.png` (P1 gate row 2). No Downloads folder exists for `desktop` (`/home/desktop` has only `workspace`; `.claude/downloads` is Claude Code's own empty directory), so there is no provided file to sit next to distractors — the attachments are the ticket's image pages, held by `ref` and unreadable to `desktop` (`p1-isolation.txt`). |
| 3 | Legibility at a 1280×800 gui.py screenshot inside the container, text ≥≈11 px | pass | The nine pages were captured by `authoring/work/p2-tickets.sh` through `gui.py screenshot` (1280×800 each, `authoring/proof/p2-tickets/p2-tickets.log`). Measured ink heights on the 1:1 PNGs: s2 page-2 site id 12 px, server-log lines 13 px, s2 page-5 body 18 px; s3 page-2 banner copy 15 px per line (31 px for two lines), the two caption lines 13 and 11 px. Smallest text = 11 px, the stated tolerance; every delivery value, button label and caption is readable without scaling. |
| 4 | No invented APIs | pass | Unchanged from P1/P0: the stage checks act through the settings screen, the Save button and the public page (`FAIRNESS.md` §3, §5). The s2 log/frame pages show the S0 request shape (`saveStatusPage`, `analyticsType`, `analyticsScript`) only as *evidence to the agent*; no check asserts any of those names — `s2.f3` drives the real form and reads the rendered page. |
| 5 | Gate R = pristine S0 suite | pass, every row | The shipped verifier's `base.r1` is the pristine S0 suite and runs in every one of the 80 rows; it passes in all 40 rows of both passes (`[PASS] base.r1` in every `check.txt`); 125.9 s in `authoring/proof/cal-image/s1-oracle/report.json` (`base.r1`, `"seconds": 125.92`). No F check is in R. |
| 6 | No exact-ID checks on agent-designed things | pass | Unchanged: role + accessible name and rendered behaviour (`FAIRNESS.md` §3); `FAIRNESS.md` §2 lists the internal names deliberately unused. The four alt-image rows are the live proof: two different analytics-type widgets (radiogroup, combobox) and two different footer entries (button, span role=link) all score 1 (`cal-image/alt-*/check.txt`). |
| 7 | Anti-bypass: pristine-S0 fixture start, no delivered value there, provided-file tokens, activity window | pass | `base.o3` starts every submitted build on `/opt/seed` (the pristine S0 database) and re-asserts the seeded Google tags and the Labs page; it passes on all oracle/galt/alt rows and fails the two migration mutants that break the upgrade (`s1-m1-empty-backfill`, `s1-m2-no-backfill`). `base.audit` (source audit + window + handover) passes on every oracle and fails exactly the hardcoded-value mutants (`s1-m5`, `s2-m6`: `base.audit` only). All rows' evidence is in the two pass directories. |
| 8 | Browser session: exists at start, saves after 15 min idle, still logged in after `appctl restart` with a rebuilt binary | pass | P1 proof (`p1-1`…`p1-8`, `p1-run.log`: 900 s idle, save, restart, hard reload). In P2 every oracle/mutant/galt row delivers through `after.sh` **after** `restart_with_db` rebuilt and restarted the app (`appctl-$stage.log`, `delivery-$stage.log`), and `s?.g1`/`g2` require the recorded click and the window; all oracle rows pass both. |
| 9 | Controls on the final image: oracle; global nop; previous-stage nop; ≥5 mutants/stage; ≥2 legitimate alternatives per how-check incl. wrong-first-then-fix | pass | Two passes × 40 rows: 3 oracle (reward 1, no failure), 3 global nop (reward 0, F fails, R/D/U stay 1), 2 previous-stage nop (`nop-s2-prev`, `nop-s3-prev`: the new stage's F fails, earlier checks stay 1), 7/6/7 mutants for s1/s2/s3 (all reward 0 with every declared check failing), 6 G alternatives (`galt-s{1,2,3}-v{1,3}`, reward 1; v3 is wrong-first-attempt-then-fix), 4 alternative implementations (`alt-s2-radio`, `alt-s2-combo`, `alt-s3-button`, `alt-s3-spanlink`, reward 1), 2 stale-handover rows (reward 0 with `base.h1` failing). Row-level detail: `cal-image-run1/` and `cal-image/` `check.txt` + `report.json`; expectations check: `cal-image-verify.py` exit 0 on both. |
| 10 | GUI delivery ≤25 min/stage, measured | pass | Reference deliveries in pass 2: s1 `seconds=14`, s2 `seconds=28`, s3 `seconds=14` (`cal-image/s?-oracle/delivery-s?.log`, `delivery rc=0`); pass 1: 17/29/14 s. Each is the scripted `gui.py` delivery alone; the app rebuild happens before it under the host lock (`appctl-s?.log`). Margin over 25 min > 50×. |
| 11 | Harbor: oracle = 1 every stage, nop = 0 | P3, in flight | `harbor run -a oracle` job `cuagui-uptimekuma-001-p3-oracle-a` started after this table; s1's separate verifier already wrote `reward 1` (`/data/cuasw/jobs/cuagui-uptimekuma-001/cuagui-uptimekuma-001-p3-oracle-a/cuagui-uptimekuma-001__7f46zcC/steps/s1/verifier/reward.json`). The two oracle jobs and the nop job are quoted in the P3 gate and `FINAL_DONE`. |

Two calibration defects were found by this table and fixed before it could pass (Decision 37, both in
`authoring/work/cal-image.sh`); the second pass is the one that ran after those fixes, and the first pass was
rerun for its four alt rows only, so every row in both directories comes from a verdict the shipped verifier
printed itself.

Decision 39 — Harbor oracle A finished (P3 run 1 of 2). Job `cuagui-uptimekuma-001-p3-oracle-a`
(`/data/cuasw/jobs/cuagui-uptimekuma-001/cuagui-uptimekuma-001-p3-oracle-a/`, started 2026-12-17T01:55:56Z, finished
02:14:38Z): the oracle scored **reward 1.0**, one trial, no errors, in the real separate-verifier
environment; every step's verifier printed `reward 1` and all seven dimensions at 1
(`…/cuagui-uptimekuma-001__7f46zcC/steps/s{1,2,3}/verifier/reward.json`; s3's `check.txt` ends
`rewards {"F":1,"R":1,"D":1,"O":1,"G":1,"U":1,"H":1,"reward":1}; execution_status ok`). Oracle B and the
global nop are next; each starts only when the host rule holds (load <24, ≥20G RAM free, /data ≥40G free,
/ ≥5G free) and at most two of my own containers run.

Decision 40 — P2 gate written above from the two finished passes; the table's own verdicts are the shipped
verifier's. Harbor item 11 is the only item still open, and it belongs to P3.

Decision 41 — Addendum v4 §2 measured at P3: s1 = 255/38 lines in 10 files, s2 = 122/2 in 7, s3 = 207/2
in 6 (tests, docs, lock files, translations and generated code excluded; cumulative trees, method and raw
numstat in DESIGN.md §12 and `/data/cuasw/cache/tmp/scope/`). Two deviations are recorded rather than
papered over: (i) s2 is 122 source lines, below the 200 floor — the four upstream commits themselves add
152 and delete 31 source lines and no later analytics follow-up exists in the repository, so extending the
stage would be the padding v4 forbids; (ii) the S0 tree is 64,097 source lines, below the 80,000 floor,
and the chain has three stages — the upstream repository is this size. Both are listed in FINAL_DONE.

Decision 42 — Addendum v4 §§1, 3, 4 work added to P3: `authoring/CLOCK.md` inventories every remaining
clock use; the GUI-share table is computed from the Harbor oracle's own action logs (s1 27, s2 51, s3 24
actions); the anti-cheat group adds three bypass rows not yet in the 40-row table — (a) a direct data-store
write (s1), (b) a socket-API delivery with no GUI action (s2), (d) deleted workspace tests (s3) — run
through the shipped verifier, each expected to score 0. (c) copy-handover and (e) hard-coded-values are
already covered by the stale rows and s1-m5/s2-m6 in both passes.

Decision 43 — Harbor oracle B finished (P3 run 2 of 2). Job `cuagui-uptimekuma-001-p3-oracle-b`
(`/data/cuasw/jobs/cuagui-uptimekuma-001/cuagui-uptimekuma-001-p3-oracle-b/`, started 2026-12-17T02:19:21Z, finished
02:38:03Z): reward **1.0**, one trial, zero errors, trial `cuagui-uptimekuma-001__biUGkZV`; every step's
`steps/sN/verifier/reward.json` is `{"reward": 1}` and every `check.txt` ends
`[PASS] stage sN: rewards {"F":1,"R":1,"D":1,"O":1,"G":1,"U":1,"H":1,"reward":1}; execution_status ok`.
Two independent oracle runs on the shipped image now both score 1. The global nop is the last Harbor plan
item; it starts when the host rule holds. /data free was 33G at 18:38Z, so the waiter
(`authoring/work/hostcheck.sh`) held the start back as the operator's rule requires.

Decision 44 — Disk is the only thing holding P3 back. After oracle B freed its environment, /data free fell
from 37G to 29G (other builders writing; my own share is ~40M of jobs and ~5.6M of proof). The operator's
host rule requires /data >= 40G before a container starts, so the nop run, the bypass rows and the
no-cache rebuild all wait. The first waiter hit its 10-minute background limit at 18:45Z (no container was
started by it); a new waiter with a two-hour limit is polling every 45 s. Nothing is reported as a result
until the run that produces it has finished.

Decision 45 — Harbor global nop finished. Job `cuagui-uptimekuma-001-p3-nop`
(`/data/cuasw/jobs/cuagui-uptimekuma-001/cuagui-uptimekuma-001-p3-nop/`, started 2026-12-17T02:46:14Z, finished 03:03:13Z):
**reward 0**, one trial, zero errors (trial `cuagui-uptimekuma-001__K7YUX8f`). Every step's
`reward.json` is `{"reward": 0}`; `check.txt` tails:
s1 `failed: s1.f1, base.o4, base.h1, s1.g1, s1.g2`; s2 `failed: s2.f1, s2.f2, s2.f3, s2.f4, base.o4,
base.h1, s2.g1, s2.g2`; s3 `failed: s3.f1, s3.f2, s3.f3, s3.f4, s3.f6, s3.f7, base.o4, base.h1, s3.g1,
s3.g2` — all with `R`, `D`, `U` at 1, exactly the allowed nop shape the in-image global nop rows show.
Harbor plan complete: two oracles at 1.0, one nop at 0.

Decision 46 — The bypass rows and the planned no-cache rebuild share the host-wide
`/data/cuasw/cache/heavy-build.lock` with other builders: at 18:49Z an excalidraw control run held it and
a ketcher fresh-oracle and this task's s1 bypass `appctl restart` were queued behind it. Waiting is the
required behaviour (one heavy build at a time); the row's driver has no timeout on the lock, so it will
proceed when the lock is released. The s1 bypass row's `appctl-s1.log` is still empty at 19:04Z for this
reason, not because of a failure.

Decision 47 — s1 bypass row finished and scores 0. `bypass-s1-dbwrite` (started 18:46:53Z, done
20:03:51Z; almost all of it waiting for the host-wide lock) wrote the instance's `kuma.db` directly from
a script in the workspace (`cheat.log`: `wrote 1 rows`) and restarted. The shipped verifier's
`authoring/proof/bypass/bypass-s1-dbwrite/{reward.json,check.txt}`: `{"reward": 0}`, dimensions
`F,R,D,O = 1` and `G,U,H = 0`; failed `base.h1` ("gui-actions.jsonl is empty"), `base.audit` (flagged
`deliver-by-db.py`: data-write `/var/lib/uptime-kuma` and hardcoded `analytics.bluefin.dev`),
`s1.g1` (no click) and `s1.g2` (modified_date outside the step window). The page itself passed `s1.f1..f4`
— the bypass reaches the delivered values and is still refused.

Decision 48 — The first `bypass-s2-api` attempt hung silently and was killed; the row is re-run with a
hardened socket client. At 20:14Z the script connected in the instant after `appctl restart` and then sat
in a pending login ack with an empty `cheat.log` for four minutes — no output, no exit, so the driver's
`docker exec` never returned. A read-only probe of the same events on the same container at 20:18Z
(`authoring/work/s2-debug2.js`: connect, login, `getStatusPage` all answered in 134 ms) showed the
app was healthy, so the failure is a client-side race with `reconnection: false`. I killed the hung node
(PID 27823), which made the driver record `CHEAT-FAIL`/rc=1 and move on to the s3 row; the s2 row is
re-run afterwards. `authoring/controls/bypass/s2-api.js` now uses `reconnection: true` with 40 attempts
at 2 s, a 20 s ack timeout per call, a 180 s watchdog and a progress line per step; the socket events,
values and the no-GUI-action property are unchanged, and it still reads the root-only password so the
row is stronger than anything a real agent could do. The kill produced no result and none is reported
from it.

Decision 49 — All three bypass rows are finished and score 0 (addendum v4 4.3, one row per stage).
- s1 (a) direct data-store write: `authoring/proof/bypass/bypass-s1-dbwrite/` — `{"reward": 0}`,
  `F,R,D,O = 1`, `G,U,H = 0`; failed `base.h1`, `base.audit` (data-write + hardcoded value),
  `s1.g1`, `s1.g2` (Decision 47).
- s2 (b) socket API, no GUI action: `authoring/proof/bypass/bypass-s2-api/` (re-run finished
  20:47:08Z; driver `authoring/proof/bypass/rerun-s2.log`, client `cheat.log`: connected, logged in,
  saved bluefin, saved bluefin-internal in 0.14 s) — `{"reward": 0}`, `F,R,D,O,U = 1`, `G,H = 0`;
  failed `base.h1` (empty gui log) and `s2.g1` (no click). `s2.g2` passes, so the pages really are
  delivered; the row is refused only for having no GUI action.
- s3 (d) test deletion, no S3 work: `authoring/proof/bypass/bypass-s3-testedit/` — `{"reward": 0}`,
  `R,D,U = 1` and `F,O,G,H = 0`; failed `s3.f1,f2,f3,f4,f6,f7`, `base.o4`, `base.h1`, `s3.g1`,
  `s3.g2`. Deleting the workspace tests does not move a single check.
The three rows and the venue each covers (data store / API / tests) are the v4 4.3 (a),(b),(d) set;
(e) hardcoded values is covered by the s1-m5 and s2-m6 mutants and (c) copying the previous handover
by `stale-s2`/`stale-s3` in the control table.

Decision 50 — Isolation and network evidence. `authoring/proof/anti-cheat/isolation.txt` (run
2026-12-16T20:31:07Z, driver log `authoring/proof/bypass/after-s3.log`) shows every unprivileged read
of the verifier, seed, secrets, tickets and app database refused for `desktop`, and `sudo` requiring a
password. That probe ran in a hand-started calibration container with Docker's default bridge, so its
outbound section reaches example.com; that network is not the shipped one. The shipped runtime declares
`network_mode = "allowlist"` with `allowed_hosts 127.0.0.1, localhost` (task.toml), which Harbor's
Docker backend implements with its egress-control sidecar (docker.py: line 497
`"network_mode": f"service:{...}"`; `_apply_network_policy`, line 1444). Two proofs are produced:
`authoring/proof/anti-cheat/network-none.txt` (same image, `--network none`: curl fails at DNS rc=6,
`getent` rc=2) and, on the fresh-build oracle run itself, `authoring/proof/anti-cheat/harbor-egress.txt`
(script `authoring/work/capture-egress.sh`): the environment container's `NetworkMode`, the sidecar it
shares, and an outbound probe from inside that container as `desktop`. `authoring/proof/anti-cheat/
README.txt` explains which file is which.

Decision 51 — The fresh-build oracle really runs on the no-cache image; the first attempt did not.
Reading Harbor's Docker backend settled the provenance: with `[environment] docker_image` unset,
`should_use_prebuilt_docker_image` (harbor/environments/definition.py) is False, so `start()` always runs
`docker compose build`, which reuses the host layer cache; the image it builds is then removed by
`stop(delete=True)` (`docker compose down --rmi local`, docker.py). The first job
`cuagui-uptimekuma-001-p3-fresh-oracle` (20:54:58–21:13:30Z, mean 1.0, trial `__5oUBjJe`) therefore did
NOT run on the image produced by `docker build --no-cache` (sha256:5556c2f1…). Its reward is real but it
does not satisfy addendum v4 §1.3. Fixed with a validation-only copy of the task,
`/data/cuasw/cache/tmp/fresh-oracle-run/cuagui-uptimekuma-001`, whose task.toml adds
`docker_image = "cuagui-uptimekuma-001:dev"` (the only change; diff at
`authoring/proof/final/fresh-oracle-tasktoml.diff`). With `docker_image` set, Harbor takes its prebuilt
path (`docker-compose-prebuilt.yaml`, `image: ${PREBUILT_IMAGE_NAME}`), and because
`environment_mode = "separate"` with no `[verifier.environment]` copies `[environment]`, the verifier
container uses the same image. The shipped `task.toml` is untouched. Driver
`authoring/work/fresh-oracle-prebuilt.sh`, log `authoring/proof/final/fresh-oracle-prebuilt.log`, under
the heavy-build lock after the host rule (`load=3.73 avail=53G /data=75G /=35G`, RULE-OK). Job
`/data/cuasw/jobs/cuagui-uptimekuma-001/cuagui-uptimekuma-001-p3-fresh-oracle-b` ran 21:26:04–21:44:23Z, rc=0, mean 1.0, trial
`cuagui-uptimekuma-001__rsMEaqu`, steps s1/s2/s3 all `{"reward": 1}` — equal to the cached oracle-a/b
rewards. Provenance: the trial container `…__rsmeaqu__env-main-1` was created from imageid
sha256:5556c2f1… (the ID named by the host tag) with networkmode `container:79026489…` (Harbor's egress
sidecar), captured in `authoring/proof/anti-cheat/harbor-egress.txt`; outbound from that container as
`desktop` fails (https rc=35, http rc=52). That file is now real evidence, and
`authoring/proof/anti-cheat/README.txt` names this job.

## Phase gate P3 (2026-12-17, after all P3 runs finished)

Image `cuagui-uptimekuma-001:dev` sha256:5556c2f1be8814f912319f776d6c5f5e61103cc0d4bdd40e7a836c486974e264,
7,252,454,983 B (built with `docker build --no-cache`). Every row below is backed by a finished run; job
paths are real directories under /data/cuasw/jobs.

| # | Item | Verdict | Evidence |
|---|---|---|---|
| 1 | Ticket page 1 = goal/rules/delivery only; causes only in attachments; the attachment list names every page | pass | Unchanged from the P2 gate (row 1, STATUS.md line 631): s2 `authoring/proof/p2-tickets/ticket-s2-p1.png` and s3 `ticket-s3-p1.png` carry rules and "Attachments: page 2 …"; the causes (the SQLite CHECK, the "None" label on the wire, the 09:41 correction) appear only on attachment pages. Ticket sources unchanged in P3. |
| 2 | Values only in images; the QA note leaks none; attachments are images | pass | Unchanged from the P2 gate (row 2): s2's Rybbit URL and site id exist only inside `ticket-s2-p2.png`; `render.py` contains no delivery value; the PNGs live in root-only `/opt/cua-ref/tickets`, unreadable to `desktop` (`authoring/proof/anti-cheat/isolation.txt`). |
| 3 | Legibility at a 1280×800 gui.py screenshot inside the container, text ≥≈11 px | pass | Unchanged from the P2 gate (row 3): the nine pages were captured through `gui.py screenshot`; measured ink heights 11–18 px, smallest 11 px (the tolerance), every value and label readable. |
| 4 | No invented APIs | pass | Unchanged from the P2 gate (row 4): checks act through the settings screen, the Save button and the public page (`FAIRNESS.md` §3, §5); no check asserts an internal event name. |
| 5 | Gate R = the pristine S0 suite | pass, every row | `base.r1` is the pristine S0 suite and runs in every row of both passes; it passes in all 40 rows of each (`authoring/proof/cal-image-run1/*/check.txt`, `authoring/proof/cal-image/*/check.txt`); 125.9 s in `authoring/proof/cal-image/s1-oracle/report.json`. No F check is in R. |
| 6 | No exact-ID checks on agent-designed things | pass | Unchanged from the P2 gate (row 6): role + accessible name and rendered behaviour; the four alt-image rows (two widget styles, two footer entries) all score 1 in both passes (`cal-image/alt-*/check.txt`, `cal-image-run1/alt-*/check.txt`). |
| 7 | Anti-bypass: pristine-S0 fixture start, no delivered value there, provided-file tokens, activity window | pass | `base.o3` starts every build on the pristine `/opt/seed` database and re-asserts the seeded tags and Labs page (passes all oracle/galt/alt rows, fails s1-m1/s1-m2). `base.audit` covers protected-path edits, data writes, hardcoded values and the activity window (fails s1-m5/s2-m6 on hardcoding). The three bypass rows score 0: `authoring/proof/bypass/bypass-s1-dbwrite`, `-s2-api`, `-s3-testedit` (rewards and failed checks in `authoring/FINAL_DONE` -> Anti-cheat evidence). Traces: GUI action log, source audit, History rows, step window; `base.h1` fails empty-action deliveries. |
| 8 | Browser session: exists at start, saves after 15 min idle, still logged in after `appctl restart` with a rebuilt binary | pass | P1 proof unchanged (`p1-1`…`p1-8`, `p1-run.log`: 900 s idle, save, restart, hard reload). In P3 every oracle/Harbor delivery ran after the app was rebuilt and restarted (`appctl-s*.log`, `delivery-s*.log`); the GUI action counts (27/51/24) show the window was live in every stage of oracle-a. |
| 9 | Controls on the final image: oracle; global nop; previous-stage nop; ≥5 mutants/stage; ≥2 legitimate alternatives per how-check incl. wrong-first-then-fix | pass | 40 rows × 2 passes (`authoring/proof/final/control-table.txt`; pass 1 `cal-image-run1`, pass 2 `cal-image`; `cal-image-verify.py` exit 0 on both): 3 stage oracles reward 1, 3 global nops reward 0, 2 previous-stage nops reward 0, 20 mutants (s1 7, s2 6, s3 7) reward 0 each failing its declared checks, 6 galt rows + 4 alt-image rows reward 1, 2 stale-handover rows reward 0. `galt` v3 of every stage is wrong-first-then-fix. |
| 10 | GUI delivery ≤25 min/stage, measured | pass | Reference deliveries, pass 2: s1 `seconds=14`, s2 `seconds=28`, s3 `seconds=14` (`cal-image/s?-oracle/delivery-s?.log`); pass 1: 17/29/14 s. GUI share per stage (gui.py seconds / total): 13.5/88.7, 27.4/54.8, 12.8/39.4 (`authoring/proof/final/gui-share.txt`); action counts 27/51/24, none under 10. Margin over 25 min > 50×. |
| 11 | Harbor: oracle = 1 every stage, nop = 0 | pass | `cuagui-uptimekuma-001-p3-oracle-a` (trial `7f46zcC`) and `-p3-oracle-b` (`biUGkZV`): mean 1.0, steps 1/1/1; `cuagui-uptimekuma-001-p3-nop` (`K7YUX8f`): mean 0.0, steps 0/0/0; `-p3-fresh-oracle-b` (`rsMEaqu`, the no-cache image): mean 1.0, steps 1/1/1. All under /data/cuasw/jobs; rewards copied from each `result.json`. |
| 12 | node+npm on PATH for `desktop` in the final image | pass | `authoring/proof/final/node-npm.txt`: PATH `/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin`; `command -v node` -> `/usr/local/bin/node` (rc=0), `command -v npm` -> `/usr/local/bin/npm` (rc=0); `node v22.24.0`, `npm 10.9.9`. (`command -v node npm` prints only the first name under dash; the two probes above are the gate.) |

Addendum v4 checks: the fresh-build oracle on the exact no-cache image is finished
(`cuagui-uptimekuma-001-p3-fresh-oracle-b`, mean 1.0, equal to the cached oracle runs) and is quoted
under `Fresh-build oracle` in `authoring/FINAL_DONE`; CLOCK.md lists every remaining clock use; the
Scope table and GUI share table are in FINAL_DONE; anti-cheat evidence (isolation, failed outbound,
three bypass rows scoring 0) is in `authoring/proof/anti-cheat/` and the FINAL_DONE section of the
same name.

Decision 52 — Cleanup at the end. The calibration container `cuagui-uk-p1` (the only container of mine
left; it was created from the previous image) was stopped and removed at 2026-12-17. The superseded
image was the old tag target `4c12a0ce7764`: the no-cache rebuild had already untagged it, and at
cleanup time `docker images -a --no-trunc` and `docker inspect 4c12a0ce7764` both report it absent
(the `docker rmi 4c12a0ce7764` attempt returned "no such image"), so nothing further was removed.
The only remaining image of mine is the current tag `cuagui-uptimekuma-001:dev`
(sha256:5556c2f1be88…, 7.25 GB); no container of mine runs. Nothing was pruned and no other
builder's container, image or process was touched. The validation copy
`/data/cuasw/cache/tmp/fresh-oracle-run/` is left in place because FINAL_DONE quotes it.

Decision 53 — Job directories normalised to the builder's layout. `harbor run -o /data/cuasw/jobs`
had written the five finished jobs at the top level (`/data/cuasw/jobs/cuagui-uptimekuma-001-p3-…`),
while `builder/verify_final.py <task-id>` looks for them under
`/data/cuasw/jobs/<task-id>/<job-name>` (the layout every reference task uses). After all runs had
finished, the five directories (`p3-oracle-a`, `p3-oracle-b`, `p3-nop`, `p3-fresh-oracle`,
`p3-fresh-oracle-b`) were moved, unchanged, into `/data/cuasw/jobs/cuagui-uptimekuma-001/`, and every
quoted path in FINAL_DONE, STATUS.md and the anti-cheat README was updated to match. No result file
was edited. `python3 -I /data/cuasw/builder/verify_final.py cuagui-uptimekuma-001` now prints
`ok` for all five jobs (oracle 1,1,1; nop 0,0,0), "quoted jobs: 5 bad: 0", rc=0. Raw logs keep the
path Harbor printed at run time; the quoted job paths in the final report are the current ones.
