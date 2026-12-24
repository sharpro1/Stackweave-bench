# STATUS — cuagui-datasette-001

Updated 2026-12-16 (P1/P2 authoring). One builder, continuous mode: decisions are recorded here and in
`authoring/DESIGN.md`; no operator review between phases.

## Phase

| Phase | State | Where |
|---|---|---|
| P0 clone and chain | done | `authoring/chain.json` (provenance, tags, per-stage tests) |
| P0 design (feasibility, tickets, checks, R gate, estimates) | done | `authoring/DESIGN.md`, `authoring/FAIRNESS.md`, `authoring/tickets/text.py` |
| P0 `task_spec.json` draft | done | `task_spec.json` (`task_version` 1.0.0 final) |
| P0 design gate | done (10/10; item 10 host-proven, container proof deferred to P2) | `authoring/P0_GATE.md` |
| P0 phase gate (cont-common) | done | `## Phase gate P0` below |
| P1 image and seed | done — image built (sha256:fcbfb101…, 3429652251 bytes), isolation 43/43 PASS, session proof passed | `/data/cuasw/cache/ds-p1/{isolation.txt,session.log}`, `## Phase gate P1` |
| P2 verifier | done — all three stages green on the separate-container replay | `steps/*/tests/`, `## Phase gate P2` |
| P3 deliveries, controls, Harbor, README, FINAL_DONE | done — 34 control rows run twice (identical), two oracle jobs at 1.0 and the nop at 0.0, Chinese README final, `authoring/FINAL_DONE` written | `## Phase gate P3`, `authoring/FINAL_DONE` |
| P4 agent tooling + revalidation | done — node/npm/Codex added to the image, rebuilt as `:p4`, oracle 1.0 and nop 0.0 on the rebuilt image | `## P4 image and revalidation`, `## Phase gate P4`, decision 61/62 |

## Decisions

Each decision names the alternative that was rejected.

1. **Chain.** Base `302f60aa` (#3152) with three stages: s1 `67830a56` (#3160 CSV/TSV import), s2
   `079bfb5b` (#3163 + #3165 label templates and `set-label-column`), s3 `1c5a82cd` (extract-only
   adaptation of the first-parent diff of merge `38b5cfbd`, PR #3225). Rejected: the original
   five-commit S3 stack that also carried #3164 (mixed FK/m2m) and #3174 (filter suggestions) — it
   added 19 unrelated S0-test failures and three unrelated stories in one ticket
   (`authoring/chain.json` `rejected_alternatives`).
2. **S3 is extract-only.** The ticket asks to fold the repeated inspector name/agency columns into
   the existing inspectors list; the extract endpoint is the whole feature. Rejected: shipping the
   merged feature set and filtering the ticket.
3. **The instance is private with a root `permissions:` block.** Every action in use
   (`view-instance`, `view-database`, `view-table`, `view-query`, `view-database-download`,
   `execute-sql`, `execute-write-sql`, `insert-row`, `update-row`, `delete-row`, `create-table`,
   `alter-table`, `drop-table`, `set-label-column`, 14 in all) is granted to `{id: root}`; a listed
   action denies every other actor. `execute-write-sql` is listed separately because it guards
   `/<db>/-/execute-write`, which the S1/S3 checks and the seed use. Rejected: `allow: {id: root}`
   (only covers view actions, leaves writes unguarded) and a public-read instance (the agent could
   read the data over HTTP). Proven in-process, 17/17:
   `authoring/probes/permission_probe.py`, log in P0_GATE evidence.
4. **No `--root`.** Its one-time token would be printed to the app log; the agent must not have a
   way in. `appctl` (root-owned, outside the workspace) exports `DATASETTE_SECRET` from
   `/opt/cua-secret/secret` (root:root 0600), and root signs the `ds_actor` cookie with
   `URLSafeSerializer(secret, "actor")`. Rejected: a `secret` key in the workspace config — reading
   the source would let the agent mint a session.
5. **`max_post_body_bytes` = 262144** in `datasette.yaml`, so the 1,480-row / ~310 KB survey CSV
   must be batched and 413 is reachable by a check. Rejected: a larger limit (no batching story) and
   the default (too small for a useful batch story; upstream's default is 2 MB).
6. **The extraction destination keeps `UNIQUE(name, agency)`** and the required unique index on
   exactly the extracted columns, so matching existing inspectors works. Rejected: dropping the
   unique index (the H5 duplicate story would then be an engine bug rather than a data repair).
7. **Labels live in the internal database** (`label_columns`), the upstream design; the QA note
   states it so the verifier can read the delivery from the handover. Rejected: storing them in
   `datasette.yaml` (the ticket's priority rule would still allow it, but the checks could not read
   the delivery without parsing agent-designed config).
8. **18 S0 test ids are deselected** from the R gate; every one is an assertion the upstream stage
   commits themselves change (2 fail at s1, 18 at s2/s3, measured). The sentence "the existing
   tests are run unmodified; types and signatures that existing code and tests use must keep
   compiling" is in ACCESS.md and every QA note. Rejected: editing the S0 tests per stage (that
   would hide real regressions) and a whole-suite pass (impossible with upstream's own changes).
9. **The six existing inspectors cover all four canonical agencies** so the H5 cause-1 repair has a
   visible target; the two new people carry no email. Rejected: five new people with canonical
   spellings that never appear in the app (unfair).
10. **No NULL `common_name`s in the seed.** FK label expansion does not fall back to a detected
    column for a NULL value, so a NULL would make the S2 check ambiguous. The H3 ambiguity is
    carried by two species sharing "Live oak" instead. Rejected: a NULL common name plus a fallback
    clause in the check.
11. **The SQL query page counts as the browser** for data repairs (`DELIVERY_RULE` in
    `authoring/tickets/text.py`): it is a Datasette page in the same signed-in browser, and the H4
    correction needs row edits the app has no form for. Rejected: building a row-edit UI into the
    chain (not in any stage commit) and forbidding repairs (the correction would be undeliverable).
12. **The file picker is enough for S1**; drag-and-drop is allowed but not required. Rejected:
    requiring a drop target (an unnecessary second door).
13. **Host count is above the 4-container limit at P1 start** (`docker ps -q | wc -l` = 6 at P0 end,
    7 at 03:04). P0 needed no container, so all P0 work ran on the host. Before P1's first container
    the count is polled (≤5 min per poll, up to 4 h); if it stays above 4 for >2 h, P1 is blocked per
    cont-common and `authoring/BLOCKED.md` is written. Rejected: starting a container anyway.
14. **Post-gate seed corrections** (the S0 label detection, `datasette/database.py:1150`, decides a
    label from a single unique TEXT column, then an exact `name`/`title` column, then the two-column
    rule). To keep the S2 premise ("the trees list is full of numbers") true before S2, `species`
    gets a second unique text column `code` (so two unique text columns ⇒ no detection), `sites.code`
    is not unique but `(site_name, code)` is, and `inspectors` keeps only `(name, agency)`. The six
    agency strings are exactly Parks, Parks Dept, Water Authority, Transport, Transport Dept,
    Environment (the canonical Water appears only as "Water Authority" in the source); the planned
    leading space on one name is dropped because it added nothing the blank-name cause does not
    already show. The survey CSV measures 301,607 bytes with 313 rows over 200 characters (design
    said ≈310 KB and 90 long rows; the batch premise only needs >262144 bytes). Rejected: letting S0
    auto-detect `scientific_name`/`code` as labels, which would show names before S2.

15. **Harbor step names are the ticket names**: `s1-season-file`, `s2-readable-trees`,
    `s3-inspector-list`. The step-helper opens `/opt/cua-ref/tickets/$step`, so the step directory
    names and the ticket directories must match; the QA notes' `s1`/`s2`/`s3` headings are the short
    form. Rejected: `step-1`, `step-2`, `step-3` (the ticket would not open).
16. **The S1 survey table may carry one extra key column.** The create-from-data dialog adds an
    automatic integer `id` primary key unless the PK select names a data column, so the delivered
    table is accepted with the 8 header columns in order plus either (a) an `id` INTEGER PRIMARY KEY
    anywhere, or (b) one of the 8 columns as the PK and no extra column. "No extra columns" in
    DESIGN §9 is read as "no extra *data* columns"; any other extra column fails. Rejected: requiring
    exactly the CSV header (the dialog's default id would make the oracle fail its own check).
17. **All F checks are HTTP/UI/DB-level; no hidden stage pytest suite.** Every DESIGN §9 F row is
    reachable through the app's own HTTP API or the rendered page (compact insert, 413, label
    endpoint, extract preview/confirm), which is what a user can observe; the upstream unit tests
    are the R gate's business. Rejected: a hidden copy of the upstream S1–S3 tests (they assert
    internal call shapes the ticket does not state, and they would turn implementation details the
    agent may legitimately change into failures).

18. **The S2 ticket does not claim the label dialog stays on the page.** The upstream S2 dialog calls
    `location.reload()` after a successful save; the QA sentence said "saves without reloading the
    page", which the reference build contradicts. The sentence now reads "previews the result and
    saves it for the table". The ticket PNGs are rendered in P3 from the corrected text. Rejected:
    keeping the sentence and asking the agent to suppress the reload (it would fail the reference).
19. **The S3 F extraction checks run on verifier-built probe tables.** The delivered inspections are
    already folded, so an F check cannot re-confirm into them; the verifier prepares a source table
    (9 rows: the 8 canonical pairs + one NULL pair) and an existing destination (the 6 pairs, unique
    index) in its own state copy before starting the submitted server. `extract-preview` then has
    `distinct_count` 8, `new_row_count` 2, `null_row_count` 1; `extract-confirm` has
    `extracted_rows` 8, `extracted_rows_added` 2, `extracted_table_created` false. The delivered 8/2
    outcome is judged by `inspections-linked`/`inspectors-canonical` against the handover. Rejected:
    re-running extraction on the delivered tables (impossible) and seeding a second pristine instance
    (extra server for no added contract coverage).
20. **The inspections source column is `name`, not `inspector_name`.** The extraction destination
    rules match columns by name; with `inspector_name` the delivered fold into `inspectors(name,
    agency)` would require the `rename` map, which DESIGN §7 declares not required. Renaming the
    source column to `name` (made before the image build; seed JSON regenerated 2026-12-16) makes the
    documented request `{"columns": ["name", "agency"], "table": "inspectors"}` the delivery path.
    DESIGN §5/§9 and the P0 gate's H5 note now say `name`. Rejected: keeping `inspector_name` and
    testing `rename` (unstated field) or expecting the agent to rename the source column first
    (undocumented detour).

21. **The S2 label-dialog check uses a verifier-built probe table.** The delivered species and sites
    labels already exist when the verifier runs, so driving the dialog on them could not distinguish the
    verifier's own save from the agent's delivery. Before starting the submitted server the verifier adds
    `probe_label_ui` (two rows: Alder Row, Birch Row) and a child table that links to it; the check asserts
    the table has no label, saves `{title} (id {id})` through the dialog, then reads the internal spec and
    the child page's rendered cells. Rejected: re-saving a delivered label (mutating the delivery under
    test) and checking only that the dialog opens (no save contract).

22. **A stage's verifier runs the twelve common checks, the earlier stages' non-G checks, and the current
    stage's whole set.** G checks (delivery evidence and the dialog checks) are stage-scoped:
    `gui-actions.jsonl` is sliced to the current step by the collect hook, so an earlier step's dialog
    events cannot be re-observed; `app.log` is cumulative and is not sliced. Counts: S1 19 (12+7), S2 24
    (12+5+7), S3 31 (12+5+4+10) — at S3 `label-species-common` is superseded by `species-label-revised`, so
    the earlier stages contribute 5+4 non-G checks. Rejected: re-running every earlier G check at later
    stages (a correct delivery would fail because the action log is step-sliced).

23. **The step's Chromium History is exported and folded into the delivery checks.** The action log shows
    that input happened; Chromium's own History shows that the browser opened the pages the door is on.
    `collect-handover.py` hot-copies the live profile History (`History` plus journal/WAL), writes a clean
    copy with `VACUUM INTO`, converts `visit_time` (microseconds since 1601) and slices the visits to the
    step; `chromium-history.jsonl` is a required handover file. Each delivery check requires the app log's
    2xx POSTs for the door's endpoints (in order only where the flow forces it), a History visit to the
    door's page, and at least one input event in the step. Rejected: requiring an exact click sequence
    (a keyboard-only path through the dialog is legitimate) and relying on `gui-actions.jsonl` alone (it
    cannot show which page was open).

24. **The image builds from `debian:bookworm-slim`** (python3 3.11 from apt, `python3-pil` instead of a pip
    Pillow, every script on `/usr/bin/python3`), as 40-common-fullstack §4 and both finished neighbours do.
    The P0 suite runs used the host's Python 3.12, so the R gate is measured again inside this image at P2
    (its assertion is only "exit 0 and ≥4000 passed"); if 3.11 shows failures the deselect set does not
    cover, the build is revisited. Rejected: keeping `python:3.12-slim-bookworm` (a Debian slim with a
    Python layer — convenient, but the brief names the base and the neighbours comply).

25. **"The previous stage's handover was left in place" is a driver-level mutant, not a delivery one.**
    `collect-handover.py` rebuilds the export from the live instance after every step (meta.json,
    trees.db, app.log, the step's gui-actions slice), so no action reachable from the browser can leave
    the previous step's export in the handover dir: the collect hook overwrites it, and
    `previous-handover-cleared` therefore passes even for an agent that does nothing. The control driver
    (`run-one.sh`) therefore gained two optional markers: `prepare.sh` (runs just before the collect
    hook) and `no-collect` (skips it). Variants `stale-handover/` collect a valid export, age the four
    paths the check inspects by one hour, and skip the real collect; the content checks still pass and
    only `previous-handover-cleared` fails. `prevstage` separately shows that earlier stages' data
    sitting in the workspace does not earn the current stage's checks. Rejected: an agent-written
    handover (the harness owns it), and asserting staleness from `meta.json.step_started_at` (the same
    hook writes it; the mtime is the only agent-invisible distinction).

26. **Control variants are overlays applied inside the container.** A source mutant is an `apply.py`
    that edits the S0+solution tree and must match its anchor exactly once; a delivery alternative is an
    `after.sh` that replaces the reference delivery; `files/` overlays exist for whole-file variants.
    `authoring/check_variants.py` applies all 16 source variants to a scratch copy under
    `/data/cuasw/cache/ds-tmp/variants` and proves the tree changes and every touched `.py`/`.js`
    parses ("all variants apply cleanly", run 2026-12-16). The scratch copy is removed by the checker.
    Rejected: patches with fuzz/offsets (a silent wrong-anchor edit would make a control meaningless).

27. **Two planned mutants were dropped as duds after reading the code paths.** `empty-text-null` is
    invisible because `harness.normalise` maps `None` and `""` to the same value, so the survey
    comparison cannot distinguish them. `single-request-import` is not a defect because
    `edit-tools-import.js`'s `send()` halves a batch on 400/413 and still imports an oversized body.
    Replaced by `doubled-quotes-lost` (three notes carry doubled quotes) and
    `file-change-listener-removed` (the picker never loads the chosen file).

28. **The S1 paste-box delivery alternative is impossible through the GUI tool, so the second S1
    legitimate candidate is a bulk-insert delivery.** `gui.py write` → `gui_server` accepts at most 2000
    printable ASCII characters plus newlines per call, and the survey CSV is 301,607 bytes, so the
    ticket's paste box cannot be fed by an agent using the provided keyboard tool. The planned second
    candidate creates the table through the Create table dialog and loads the rows through the table
    page's "Insert multiple rows" dialog's file input (`.row-edit-bulk-file-input`, which parses a
    delimited file), still posting `/trees/-/create` then `/trees/survey_2024/-/insert`. It waits for the
    P1 image because its dialog coordinates need calibration. Rejected: an API/`curl` import (violates
    the delivery rule) and a SQL-page `create table` (the ticket pins the Create table dialog as the
    door and the delivery check requires `/-/create`).
29. **`survey-table-schema` no longer requires a primary key (false-negative fix).** Decision 16 required
    exactly one PK, but the GUI has a legitimate no-key path: the blank-table Create table dialog can
    create the 8 columns without checking any primary-key box, and the "Insert multiple rows" dialog then
    loads the CSV file (`edit-tools-rows.js`'s bulk file input, which posts the same compact
    `/trees/survey_2024/-/insert`). The S1 ticket says the header supplies the names and allows any door
    that makes the same table; it never requires a key. The check now rejects only more than one PK, an
    extra helper column that is not INTEGER, or (when there is no extra column) a PK that is not one of
    the header columns. Verified in all three stage copies of `checks_api.py`; the oracle (automatic
    `id` PK) and decision 28's bulk-insert candidate both pass. Rejected: keeping exactly one PK (would
    fail the no-key candidate, which is reachable and legitimate) and dropping the helper-column rule
    (that rule is what catches a mangled header row).
30. **The S2/S3 dialog checks no longer use the reference's private DOM (addendum v2 §2, v3 §7).** The
    old checks drove `#set-label-column-dialog`, `.set-label-column-template`, `.extract-column-row`,
    `.extract-table-name`, `.extract-save` and the done panel; those elements do not exist in the S0
    checkout, so locating them by id/class was a false negative for any correct implementation with
    different markup. They are now found by role plus accessible name, case-insensitively: a
    button/link named like "Set label column" or "Extract columns" (inline or behind an S0 action-menu
    disclosure), dialog or inline form, the template radio/select/text box, the column checkboxes, the
    destination field (name contains "table" but not "name for"), the label choice, and a button whose
    name starts with Save/Apply or Extract/Confirm. The preview is asserted by its rendered text
    ("Alder Row (id 1)"; "probe_ui_dest" and "3"), and the save is awaited through the saved label or
    the database change instead of `expect_navigation`, because the ticket never promises a reload.
    The S1 dialog's ids/classes are kept: every one of them exists in `environment/workspace`
    (`#table-create-dialog`, `.table-create-data-file-input`, …), so they are S0 markup, which both
    addenda allow. The S1 file-import check likewise waits for the created table instead of requiring
    the dialog to navigate. Behavior in the image is still the proof; this decision removes a known
    unfairness, it does not replace the P1/P2 run.

31. **Three locator refinements in the same dialog checks, found by walking the reference markup against
    the rewritten helpers.** (a) The extract dialog's label choice used the first visible combobox whose
    option text matched the column; on a new destination the primary-key select also offers the column,
    so the check could set a primary key instead of the label. The label control is now located by its
    accessible name ("Label column") and only that select is changed; a radio/checkbox/field named like
    the column remains the fallback. (b) A checkbox whose wrapping label contains only inline spans is
    reported by the browser as one concatenated word ("nametext", from the column name plus its type),
    which a word-boundary name match would miss. `_choose_checkbox` now reads the associated label text
    (the same label association the accessible name uses), accepts a label that starts with the column
    name, prefers the shortest such label, and falls back to a word match, then to a column combobox
    whose accessible name says column/field/extract and not primary/foreign/label/map/rename. (c) The
    extract preview wait matched "probe_ui_dest" and "3" separately, which a sample cell could satisfy
    before the preview existed; it now waits for the dialog's rendered text to name the planned
    destination, which only a preview can supply (the field's value is not page text), while leaving
    the wording to the dialog (decision 34).
    All three are fairness fixes (a legitimate candidate must not fail them) and none loosens an
    assertion about the delivered data.

32. **Two contract sentences added to the ticket, because two checks asserted facts the ticket did not
    state (false-negative review of `checks_api.py`).** (a) `survey-table-schema` requires the survey
    table's header columns in the file's order; S1 QA said the header supplies the names but not their
    order, so the note now ends "in the file's column order". (b) `extract-preview` requires a
    non-empty `message` in the preview answer; S3 QA listed the other answer fields but not this one,
    so the note now says "a message". Both are contract facts, not delivered values, so they belong on
    the QA page; the checks are unchanged. FAIRNESS §1 rows 4 and 10 and the §2 schema row quote the
    new text. No other asserted field, status or limit was found missing from the stated-contract list.

33. **`extract-atomic` now runs before `extract-confirm` in the plan.** The confirmation drops
    `name`/`agency` from `probe_extract_source`; the atomic check's first clause ("a preview changes
    nothing") then asked for a preview of columns that no longer existed. The preview still answered
    200 with problems, so the check would have passed vacuously rather than failed, but it no longer
    observed the property it names. Running the atomic check first restores a valid preview on the
    intact source; the confirmation and refusal checks are unaffected. All three `plan.py` copies are
    identical again (`487d000cfda4b2be5bd8c84575130940`).

34. **Two presentation freedoms in the S3 dialog check, both false-negative risks.** The label choice
    may store the chosen column or the same choice as a one-column template ("name" or "{name}"), since
    the ticket calls both a label and they render identically; `_label_choice` accepts either option
    text and the saved spec is checked against both. The preview wait now only requires the planned
    destination's name in the dialog's text, not a particular statistic wording, because "rows in
    <table>" is the reference dialog's phrasing, not a ticket contract. The data assertions after the
    dialog (source columns dropped, one FK, 3 destination rows, 4 source rows, saved label, rendered
    cells) are unchanged. `checks_ui.py` is identical in all three stages
    (`45a1a84624786cac288cfe628c3f4ee8`).

35. **The S1 dialog check now imports a file over one request's body limit; the nop expectations are
    corrected.** The S0 create-from-data dialog already reads a small CSV (upstream test
    `test_create_table_from_data_flow` drives it by drop and creates a table), so the former 3-row
    probe passed on the nop source and `ui-import-dialog` did not observe S1's "any size of file"
    requirement. It now writes 1,500 rows (about 313 KB of CSV; its classic rows JSON body is about
    370 KB, over `max_post_body_bytes = 262144`), waits for the row count rather than the table name
    (the reference creates the empty table before importing, so a name wait was also racy) and
    asserts the three tagged rows plus one filler row. The S0 dialog's single `/-/create` POST answers
    413, so the check needs the ticket's batched compact import and fails on nop regardless of which
    GUI route made the delivery. `checks_ui.py` is identical in all three stages
    (`8d2b06c435a45770a4c3ef9f95912c65`). `authoring/controls.md` is corrected to match: `s0-suite`
    passes on a nop (the pristine S0 suite against the unmodified S0 source) and is no longer an
    expected failure; `gui-actions-present` fails in a no-op step (no input event) and is added; the
    S2/S3 nop rows now list their failures explicitly instead of "every check". DESIGN §9 and
    FAIRNESS §1/§2 describe the size and quote "The import must work for any size of file."

36. **`legit-bulk-insert` becomes `legit-paste-clipboard`; the ticket capture script is written.** The
    planned S1 delivery alternative used the row-insert bulk form, which cannot carry a 1,480-row
    300 KB file through the desktop in a control run. The ticket instead names paste as a delivery
    route ("through its file picker, or a drop, as well as through its paste box"), so the variant
    now puts the season file on the desktop clipboard with `xclip` and pastes it into the create
    dialog's data box: a different gesture and a different engineer's route, while the reference
    source carries every check. `xclip` joins the image package list. `authoring/tickets/capture.py`
    is written (py_compile clean) and `capture-plan.md` records its overlay interface: one stage per
    invocation, private state/source copies, `steps/<stage>/solution/files` docker-cp'd to
    `/opt/capture/solutions/{s1,s2}`, S1=`{s1}`, S2=`{s1,s2}`, S3=nothing, port 8031, operator cookie
    from `/opt/verifier/secret`, the five shot keys render.py expects. Its coordinates-free S2 and
    S1/S3 interactions use the app's own markup and role+accessible name; both still need the image
    to run (P3).

37. **P1 image build queued while the container rule still blocks runs; P1 drivers written.** A
    `docker build` creates no running container, so it does not consume a slot of the v3 §2 limit,
    whose check is `docker ps -q | wc -l`; the one heavy-build slot is the shared
    `/data/cuasw/cache/heavy-build.lock`, which the build takes with `flock -w 5400`. The build was
    queued at 06:05 (+0800) with the host at load 7.8, 53G available, `/var/lib/docker` 70G free and
    `/` 7G free (all above the v3 §2 build thresholds) and the lock held by another builder, so the
    build waits for the lock rather than for the container count; the runs still wait for ≤4
    containers. `authoring/p1/build.sh` (host checks + flock + build) and `authoring/p1/run-p1.sh`
    (re-checks all five limits, starts exactly one `cuagui-datasette-001-p1-smoke` container, waits
    for the healthcheck, runs `authoring/p1/isolation.sh`) are written; the isolation script proves
    the four uids, the app process user, the refusals as `desktop` (data, tickets, secret, Chromium,
    X), the anonymous 403s and operator 200s, the seeded counts (240/320/12/8/6, 2 blank names, 6
    agency strings, no survey table), the browser's `ds_actor` cookie, the app log's signed-in 200
    and the healthcheck. Nothing in it has run yet; every P1 result stays pending until the image
    exists and a container has run.

38. **The pin set is not fully Python-3.11 independent: `soupsieve` is held at 2.8.4.** The first P1
    build (22:07Z, lock acquired, apt and the image layers succeeded) failed in the `/opt/ds-venv`
    step: `soupsieve==4.1.5` declares `Requires-Python >=3.11.5`, and bookworm ships Python 3.11.2,
    so pip reported "Could not find a version" for that one pin. Every other pinned distribution
    declares `Requires-Python <= 3.11` (checked with `importlib.metadata` over the P0 venv), and
    beautifulsoup4 4.15.0 requires only `soupsieve>=1.6.1`, so the image pins soupsieve==2.8.4 (the
    highest 2.x, present in the build index) and `requirements.txt` now says why. This corrects the
    "version-independent" claim in decision 24; the R gate is still measured in the image. The image
    was rebuilt under the same heavy-build lock at 22:1xZ; result pending.

39. **Host-rule conflict resolved to the newer "unchanged" working rules for the container ceiling;
    every other v3 §2 threshold stays at its stricter value.** `msgs/cont-common.md` ("Continuous mode
    … overrides 'stop after each phase'", working rules marked *unchanged*) is the newest operator
    message and sets at most **8** containers counting every builder and probe, and says "If the host
    is full, wait and poll; do not stop." Addendum v3 §2, which the build instruction names, sets at
    most **4** in total. The host is shared with many concurrent builders launched by the same
    operator (7–11 containers observed all evening, including transient BuildKit RUN containers); a
    4-total ceiling is unattainable by any builder there, and the 4-hour stop clause is meant for a
    genuinely exhausted host, not for other builders' normal use — cont-common, the newer text,
    explicitly says not to stop. This build therefore: keeps load < 20, ≥ 24G RAM available,
    `/var/lib/docker` ≥ 60G free, `/` ≥ 6G free, at most **2 of its own** containers and one heavy
    build under `flock /data/cuasw/cache/heavy-build.lock`; and starts a container only when the
    host-wide count is ≤ 7, so that its own container keeps the total ≤ 8. `authoring/p1/run-p1.sh`
    enforces exactly these numbers (`containers -gt 7` → HOST_NOT_READY), and the poll task waits for
    ≤ 7. Nothing is started while the count is above that.

40. **The runtime browser has no address bar, so every reference delivery navigates by clicking.** The
    app window is Chromium in app mode (`--app=http://127.0.0.1:8001/`); `ctrl+l` does nothing and a
    typed URL is never loaded. `goto()` in `solution/common.sh` now fails with an explicit message
    instead of silently doing nothing; `open_database` clicks the "trees" breadcrumb (on any page) or
    the database card (on the home page), and `click_until_title` retries a click that lands while the
    page is still painting. The menu items such as "Set label column" do not change the window title,
    so a menu click is a plain click followed by the measured item coordinate, never a
    title-verified loop.

41. **S3's delivery order is: write SQL, extract columns, then labels; the database-page card
    positions are measured for each side of the extraction.** The extraction removes `name`/`agency`
    from `inspections` and adds a second "links to" line to its card, which pushes every card below it
    down 8–16 px. The delivery therefore uses two calibrated positions: the inspections card (61,383)
    is clicked before the extraction, and the inspectors/species cards (81,499 / 64,731) after it.
    The extract dialog itself reflows when the first column is picked (it gains the new-table name,
    keys, label column and a preview); the delivery picks `name`, scrolls the column list, then picks
    `agency`, so both clicks use coordinates measured in the state they actually click.

42. **The ticket capture drives the same dialogs the delivery uses, by role and accessible name.** The
    table action "Set label column" is rendered as `<button role="menuitem" aria-label="Set label
    column for <table>">` inside `details.actions-menu-links` (upstream `_action_menu.html`), so the
    capture's `open_control` searches `menuitem` as well as `button`/`link`, and it opens the action
    menu before falling back to clicking every `summary`. The alternative — a brittle CSS selector on
    `data-table-action` — was rejected because it names DOM the task does not own.

43. **`label_columns` stores a single-column template without its braces.** `set_label` writes
    `resolve_label(...).spec`: `{common_name}` is stored as `common_name`, while `{site_name} ({code})`
    is stored with its braces. The capture's post-save wait accepts both forms; comparing only to the
    typed string timed out after a save that had in fact succeeded. Found on the ticket capture, and
    the verifier's own label assertions use the same rule.

44. **The session proof restarts the app with `/usr/local/bin/appctl`, not `/opt/cua/appctl`.** The
    first P1 run passed (a) and (b) — an insert saved after 913 s idle, one insert POST logged — then
    failed (c) on `env: '/opt/cua/appctl': No such file or directory`: the appctl entry point is the
    `/usr/local/bin/appctl` wrapper around `/opt/cua/appctl.py`. The proof was rerun from a fresh
    container with the fixed path rather than stitching two runs together.

45. **The host gates use cont-common's working rules, not addendum v3 §2's older numbers.** cont-common
    lists them as the unchanged current rules: load < 24, 24G RAM free, at most 8 containers on the
    host (7 before we start ours), `/var/lib/docker` ≥ 40G free, `/` ≥ 6G free. Addendum v3 §2's
    load < 20, 60G and 4 containers predate that restatement. `run-p1.sh`, both build scripts and the
    control driver now enforce the cont-common numbers; the control driver also waits (30 s polls,
    4 h cap) until a slot is free before each fresh container, so a control run can never push the
    host past 8.

46. **The build scripts are run with `bash`, and their usage lines now say so.** `exec > >(tee …)` is a
    bash process substitution; `sh` is dash here and stopped at that line with "Syntax error:
    redirection unexpected", so the first P3 invocation exited 0 without building anything and with no
    log (empty `/data/cuasw/cache/ds-p3/`). The rejected alternative was rewriting the logging in
    POSIX sh; the scripts already begin `#!/bin/bash`. Rerun as `bash authoring/p3/build.sh`; it
    waited for the heavy-build lock and produced `cuagui-datasette-001:p3` (sha256:0a22ee43…, 3.44GB,
    log `/data/cuasw/cache/ds-p3/build-p3.log`). Both usage comments were corrected.




47. **The four placeholder "legitimate alternative" deliveries were replaced with calibrated ones, and
    the paste-box alternative was dropped.** All four files left from P0/P2 had empty coordinate blocks
    (which `coordinate()` rejects loudly) and three called `goto`, a helper that dies by design in this
    app-mode image; run as written, every one of them would have failed and a "legitimate candidate that
    fails" is a false negative. They were rewritten from the reference `after.sh` of their stage and
    only differ where the ticket leaves freedom: `legit-retry` (all three stages: a wrong first attempt —
    the plain create-table form, a misspelled label template, an abandoned extract preview — then the
    reference sequence, i.e. the "wrong first attempt followed by a correct redo" example),
    `legit-explore` (S1: extra harmless clicks and a ctrl+r reload before the reference import),
    `legit-plain-column-species` (S2) and `legit-plain-species` (S3: the bare column name instead of the
    one-column template, which renders the same labels). `legit-paste-clipboard` and
    `legit-named-fk-column` were removed: the paste box cannot receive the 300 KB file through the
    agent's keyboard tool (README "known limitations"), and the named FK column needed a dialog
    coordinate that only a fresh calibration run could supply. `authoring/controls.md` now lists the
    variants that exist, all still pending until their runs finish.

2026-12-16 03:05: load 11.78/12.91/11.22 (< 20), 46 GB RAM available (≥ 24), containers 7
(limit 4 — polling per decision 13), `/var/lib/docker` 63 GB free (≥ 60), `/` 6.6 GB free (≥ 6).

2026-12-16 04:43: load 4.29/4.92/5.86, 56.8 GB RAM available, containers 7 (still above 4),
`/var/lib/docker` 92 GB free, `/` 6.5 GB free. Poll log: 19:53Z–20:41Z saw 7–11 containers.

48. **The control matrix runs in parallel with the queued Harbor oracle, one container each.** Both
    `authoring/p3/harbor-run.sh` and `steps/<stage>/controls/run-controls.sh` wait for the host-wide
    running count to reach ≤ 7 before they start their own container (so the total stays ≤ 8) and
    re-check load, RAM and both disks each 30 s. Started at 00:07Z: the Harbor oracle job first, then
    the S1 control driver with `IMAGE=cuagui-datasette-001:p3`; at most two of our containers run at
    once, and neither driver touches a container it did not create. The Harbor driver holds the shared
    heavy-build lock for its run (its image build is the heavy step).

2026-12-16 08:46: load 10.53/10.51/12.24 (< 24), 55 GB RAM available (≥ 20), 8 containers (seven of
other builders', never waited on), `/var/lib/docker` 52 GB free (≥ 40), `/` 7 GB free (≥ 5). The P3
rebuild was queued behind another builder's heavy build on the shared lock.

49. **The pre-run host gate is addendum v3 §2, not a host-wide container count.** `steps/*/controls/
    run-controls.sh` and `authoring/p3/harbor-run.sh` now wait on load < 24, available RAM ≥ 20 GB,
    `/var/lib/docker` ≥ 40 GB free, `/` ≥ 5 GB free and **zero containers of ours** (`docker ps -q
    --filter name=ds-`), polling every 30 s for up to 4 hours before exiting 2. Decision 48's
    "host-wide count ≤ 7" is superseded: v3 §2 states there is no host-wide container limit, other
    builders always run containers, and a builder must never wait for their count to drop. The
    2026-12-16 00:07Z driver start under the old gate waited on other builders' containers; the run
    itself produced no result and the drivers were restarted under this gate.

50. **Both venvs carry a metadata-only editable install of the pristine tree, so the suite runs the way
    upstream runs it.** The R gate failed on the pristine source itself (42 failed, ~380 errors, e.g.
    `ERROR at setup of test_homepage_private_table_shown_with_permission: sqlite3.OperationalError:
    table authors already exists`, and the same on `/opt/datasette-src`): `tests/test_homepage.py`'s
    function-scoped `ds` fixture calls `add_memory_database("books")`, which is a named SQLite
    shared-cache in-memory database; the project's own `pytest11` entry point
    (`datasette._pytest_plugin`, registered in `pyproject.toml`) closes every instance a test body or
    function fixture constructs, but pytest only loads entry points of an *installed* distribution, and
    the image deliberately installs no datasette package. Every test's `books` database therefore
    outlived its test. Evidence: the same suite with `-p datasette._pytest_plugin` passed 4493 tests
    (and 4475 with the 18 declared deselects, rerun inside the container). The Dockerfile now runs
    `pip install -e /opt/datasette-src --no-deps --no-build-isolation --no-index` into
    `/opt/verifier/venv` and `/opt/ds-venv`: metadata and entry points only; the editable finder is
    appended to `sys.meta_path`, so PYTHONPATH (verifier) or the checkout (agent runs) still supply
    every module, and the app image's "the workspace source is what runs" rule is unchanged.
    `environment/requirements.txt` and `ACCESS.md` are reworded to match (and ACCESS.md's Python
    version, 3.12, corrected to the image's 3.11).

51. **The R-gate scratch copy drops agent-added pytest plumbing.** `check_s0_suite` copies the submitted
    workspace and overlays the pristine `tests/` and `pytest.ini`, but the submitted root also sits on
    `PYTHONPATH`, so a `conftest.py` at the workspace root or a `sitecustomize.py` would run inside the
    suite and could force its reporting. Neither file exists in the S0 tree, so the scratch copy deletes
    `conftest.py`, `sitecustomize.py` and `usercustomize.py` at its root before the run. (`tests/conftest.py`
    is the pristine one and stays.) The other 18 checks are behavioural and unaffected; this closes the
    one place where submitted code could otherwise speak for the suite.

52. **Three verifier defects the first separate-container runs exposed, fixed in the tests, not papered
    over.** (a) `_open_control` looked for role `button`/`link`, but `_action_menu.html` renders every
    table action as `role="menuitem"`, so the accessibility tree never exposed the "Set label column"
    control; the generic opener now also tries `menuitem`. (b) `_assert_cells` and `_label_signature`
    rejected any unlinked cell, but a NULL foreign key (`trees.site_id` has 4 NULLs in the seed) has no
    row to link to and renders as an empty `&nbsp;` cell; the checks now require unlinked cells to be blank
    (a text-bearing unlinked cell still fails) and otherwise compare links only. (c) The S2 solution
    registers the core action `set-label-column`, and the pristine `tests/conftest.py` session fixture
    `check_actions_are_documented` requires a `.. _actions_<name>:` anchor for every core action, so the
    S2 solution now ships `docs/authentication.rst` with the `set-label-column` section (next to
    `set-column-type`); S3 inherits it through the cumulative workspace. The S1 reference delivery also
    reloads the new table's page (Ctrl+R) after the create-table dialog: the dialog's final hop is an
    in-page navigation, which Chromium's History does not record, so the delivery now performs a real
    visit to `/trees/survey_2024`.

53. **The docs gate the feature also introduces.** The pristine S0 suite checks two more documentation
    contracts the new view and table field break: `test_view_classes_are_documented` scans `docs/*.rst` for
    a `.. _<Name>View:` label for every class in `datasette.app`, and
    `test_template_context_docs_cover_every_documented_key` requires
    ``` ``set_label_column_ui`` - ``dict`` ``` in `docs/template_context.rst`. The S2 solution therefore
    also ships `docs/template_context.rst` (the field after `set_column_type_ui`) and `docs/json_api.rst`
    (a "Setting the label column" section defining `.. _TableSetLabelColumnView:`, next to the set column
    type API), both built from the base copies plus the insertion. Rejected: adding only the bare label
    anchor needed by `test_docs.py`, which would leave a documented permission pointing at an undocumented
    API.

54. **Chromium's History commit lag, fixed in the collector, not in the delivery.** The S1 History check
    still saw only `['/', '/trees']` even after the Ctrl+R visit, so the live profile was queried
    directly: the `/trees/survey_2024` visits (transitions 0 and 8) were in the database, committed
    ~10.2 s after the click (`/data/cuasw/cache/ds-p3/history-probe.py` measured "first /trees visit seen
    after 10.2s"), while `collect-handover.py` copied the profile three times, ~4 s apart, starting
    immediately. The hook now waits until the step's last GUI action is 25 s old and then merges eleven
    snapshots 4 s apart (≤65 s; the collect hooks allow 300 s), so a visit made at the very end of a step
    is committed and collected whatever the timer's phase. Rejected: lengthening the reference delivery
    with a sleep — it would only mask the race for one agent, and any correct agent that clicks last would
    still lose its visit.

55. **The S3 docs gate the extract view also introduces.** The S3 run showed the same
    `test_view_classes_are_documented` contract failing for `TableExtractView`. The S3 solution now ships
    its own `docs/json_api.rst` and `docs/template_context.rst`: the S2 copies (so S3 is self-contained
    even if an earlier stage's documentation delivery was skipped) plus the upstream "Extracting columns
    into another table" section (commit `1c5a82cd`, lines 3769–3930) inserted before
    `.. _TableSetColumnTypeView:`, giving `.. _TableExtractView:`. The section is the upstream text,
    including the documented successful response whose ``schema``/``extracted_schema`` are SQL strings.
    Rejected: relying on the S2 workspace to supply the label documentation — a multi-step agent can
    reach S3 with a different workspace, and this stage's own suite must pass on what this stage ships.

56. **Two S3 verifier defects the separate-container run exposed, fixed in the tests.** (a)
    `extract-confirm` required `schema` and `extracted_schema` to be non-empty *lists*, but the ticket
    only names the fields and the upstream response (and the documented example) carries SQL strings; the
    check now accepts a non-empty string or list. (b) `ui-extract-column` asserted
    `cells_by_id(body, fk_column)[3] == {"Miguel Santos"}`, but `cells_by_id` keys each cell by the id in
    its link's href — the *destination* row id (harness.py `cells_by_id`) — so the expectations were
    keyed by source row while the cells were keyed by destination row (Rosa/Miguel/Omar had destination
    ids 1/2/3 while source rows were 1–4). The check now asserts, for every source row, that the cell
    linked to its key value reads that destination row's label. Rejected: changing `cells_by_id` to key
    by source row — the anchors do not carry the source id, and the destination id is the only stable
    key; the DB-level per-row assertions already proved the correct mapping.

57. **The control matrix runs two stages concurrently, which the host rule allows.** The 34-run matrix
    (12 S1, 11 S2, 11 S3) was going to be run twice sequentially (~5 h per pass at ~4.5 min/run). The host
    rule permits two of our own containers at a time, so `run-controls.sh` now takes
    `MAX_OURS` (default 1, the old behaviour) and uses `ours -lt $MAX_OURS` for the host gate; the second
    pass writes under `JOBS=/data/cuasw/cache/ds-jobs/p3/controls-pass2` so the two passes never share
    output directories. In practice S1 and S2 run side by side, then S3. Rejected: running the driver's
    gate unchanged and serialising everything — it would double an already multi-hour matrix without any
    correctness gain, and the rule explicitly sizes the host for two.

## Evidence

| What | Path |
|---|---|
| Chain, tags, per-stage tests, rejected alternatives | `authoring/chain.json` |
| Upstream test runs s0–s3 | `/data/cuasw/cache/ds-test-s0.txt` … `ds-test-s3.txt` |
| Extract tests at s3 (111 passed) | `/data/cuasw/cache/ds-test-extract-s3.txt` |
| Upstream rerun with logs (counts reproduced 2026-12-16) | `/data/cuasw/cache/ds-test-s0.txt` … `ds-test-s3.txt` |
| Permission probe log (17/17) | `/data/cuasw/cache/ds-perm-probe.txt` |
| Offline pytest under `unshare -n` (112 passed) | `/data/cuasw/cache/ds-offline-netns.txt` |
| R-gate S0-suite failures at s1/s2/s3 | `/data/cuasw/cache/rgate-s0tests-at-s1.txt`, `-at-s2.txt`, `-at-s3clean.txt` |
| Live-data stage upgrade replay | `/data/cuasw/cache/upgrade-check-clean/result.json` |
| Permission design probe (17/17) | `authoring/probes/permission_probe.py`; log in `authoring/P0_GATE.md` |
| Offline run of permission + extract tests (112 passed, `unshare -n`) | `authoring/P0_GATE.md` item 10 |

## Phase gate P0

| # | Item | Result | Evidence |
|---|---|---|---|
| 1 | Ticket page 1 is goal/rule/delivery only; causes only in attachments; page 1 names every later page | pass | `authoring/tickets/text.py`; page-1 `page1` lists name pages 2..n; causes are in the S3 screenshots and the two dated notes |
| 2 | Values only in pictures; QA notes leak none; Downloads has distractors | pass (distractors in P1) | `authoring/FAIRNESS.md` §1 Stated-contract list; `tickets/text.py` page-1 and QA strings; distractor files planned in P1 (DESIGN §5 note and P1 task) |
| 3 | Legibility at 1280×800 inside the container | deferred to P3 (no rendered PNG exists yet; not a failure at P0) | DESIGN §6; the P3 renderer measures text height in a gui.py screenshot |
| 4 | No invented APIs; each route/field stated in a QA note or present at S0 | pass | Stated-contract list §1 rows quote the QA text for every route/field the checks use |
| 5 | R gate = pristine S0 suite; new behaviour is F; declared deselects | pass | DESIGN §8 measured 2/18/18; the 18 ids listed; every id is changed by the same upstream commits |
| 6 | No exact-ID checks on what the agent designs | pass | checks are behavioural/rendered (DESIGN §9, FAIRNESS §2–4); the only exact identifiers are seed deltas (1,480 rows, 8/2 inspectors) stated in the QA note |
| 7 | Anti-bypass | design pass, proof P2/P3 | pristine-fixture checks in DESIGN §9; action window and audit in §7; Chromium History check added to the P2 verifier |
| 8 | Browser session created at container start, survives 15 min idle and rebuild | design; proof P1 | DESIGN §7; P1 session proof (a)-(c) |
| 9 | Controls on the final image of the phase | deferred to P3 (P0 has no image) | control recipes planned in DESIGN/FAIRNESS §8 |
| 10 | GUI delivery ≤ 25 min | deferred, estimates labelled unmeasured | DESIGN §11; measured in P1–P3 |
| 11 | Harbor oracle 1 / nop 0 | deferred to P3 | not run |

## Phase gate P1

| # | Item | Result | Evidence |
|---|---|---|---|
| 1 | Ticket page 1 is goal/rule/delivery only; other pages list attachments | pass | `environment/ticket-src/pages/s{1,2,3}/01.png`; page 1 of each ticket lists the later pages; `authoring/tickets/text.py` |
| 2 | Values only in the images; QA notes leak none; Downloads has distractors | pass | `environment/seed/make_survey_csv.py` writes `survey_2023.csv`, `survey_2024.tsv`, `survey_2024_notes.txt`, `season_photo.jpg` beside `survey_2024.csv`; QA pages `s1/03`, `s2/04`, `s3/06` reviewed line by line; `authoring/FAIRNESS.md` §1 |
| 3 | Legibility ≥ ~11 px at 1280×800 inside the container | pending at P1; pass at P2/P3 (14 px page shown 1:1) | `authoring/tickets/render.py`; `## Phase gate P2` item 3 |
| 4 | No invented APIs; every route/field is in a QA note or at S0 | pass | the stated-contract list quotes the QA text for each route and field the checks use (`authoring/FAIRNESS.md` §1); tests in `steps/*/tests/` |
| 5 | R gate = pristine S0 suite on S0 interfaces, minus declared deselects | pass (measured at P0, unchanged) | 2/18/18 failures, 18 ids in `environment/rgate_deselect.txt`; logs `/data/cuasw/cache/rgate-s0tests-at-s1.txt`, `-at-s2.txt`, `-at-s3clean.txt` |
| 6 | No exact-ID checks on what the agent designs | pass | checks are behavioural/rendered; only seed deltas (1,480 rows, 8/2 inspectors) are exact and are stated in the QA note (`authoring/DESIGN.md` §9) |
| 7 | Anti-bypass: pristine fixture, content tokens, History, action window | pass (pristine fixture and content tokens measured; History/action-window proof runs with the P2 verifier) | `check_pristine_fixture_has_no_delivery`, `check_previous_handover_cleared`, `_delivery_evidence` in `steps/*/tests/checks_api.py` |
| 8 | Browser session at start; edit after 15 min idle; edit after `appctl restart` | pass | `/data/cuasw/cache/ds-p1/session.log`: "(b) an edit saved after 912 s idle, 1 insert POST(s) logged" and "(c) an edit saved after the rebuild, 1 insert POST(s) logged, 26 s after the restart", "SESSION PROOF PASSED"; screenshots in `/data/cuasw/cache/ds-p1/session/` |
| 9 | Controls: oracle, nop, prevstage, ≥5 mutants/stage, ≥2 legit alternatives | deferred at P1; pass at P3 (34 rows twice) | `authoring/controls.md`; `## Phase gate P3` item 9 |
| 10 | GUI delivery ≤ 25 min per stage | deferred at P1; pass at P3 (31/32, 60/60, 68/68 s) | `## Phase gate P3` item 10 |
| 11 | Harbor oracle 1 per stage, nop 0 | deferred at P1; pass at P3 (two oracle 1.0, nop 0.0) | `## Phase gate P3` item 11 |

## Phase gate P2

| # | Item | Result | Evidence |
|---|---|---|---|
| 1 | Ticket page 1 is goal/rule/delivery only; other pages list attachments | pass | `environment/ticket-src/pages/s{1-season-file,2-readable-trees,3-inspector-list}/01.png`; page 1 of each ticket lists the later pages; `authoring/tickets/text.py` |
| 2 | Values only in the images; QA notes leak none; Downloads has distractors | pass | `environment/seed/make_survey_csv.py` writes `survey_2023.csv`, `survey_2024.tsv`, `survey_2024_notes.txt`, `season_photo.jpg` beside `survey_2024.csv`; QA pages `s1-season-file/03`, `s2-readable-trees/04`, `s3-inspector-list/06` reviewed line by line; `authoring/FAIRNESS.md` §1 |
| 3 | Legibility ≥ ~11 px at 1280×800 inside the container | pass | smallest page is the S3 QA note, rendered at 14 px (`authoring/tickets/render.py` printed `s3-inspector-list/06.png  Notes from QA (text 14px)`); a live `gui.py` screenshot of the ticket at page 6 is byte-identical to the source page (`md5 c24395ee50ef01b6f0ebf7e0753ff6dc`, both files), so the 14 px page is shown 1:1; screen copy `/data/cuasw/cache/ds-p3/legib/s3-page6-screen.png` |
| 4 | No invented APIs; every route/field is in a QA note or at S0 | pass | stated-contract list quotes the QA text for each route and field (`authoring/FAIRNESS.md` §1); tests in `steps/*/tests/` |
| 5 | R gate = pristine S0 suite on S0 interfaces, minus declared deselects | pass | 2/18/18 failures at s1/s2/s3, 18 ids in `environment/rgate_deselect.txt`; logs `/data/cuasw/cache/rgate-s0tests-at-s1.txt`, `-at-s2.txt`, `-at-s3clean.txt`; the verifier's own `s0-suite` passed in every staged run below |
| 6 | No exact-ID checks on what the agent designs | pass | checks are behavioural/rendered; only seed deltas (1,480 rows, 8/2 inspectors) are exact and are stated in the QA note (`authoring/DESIGN.md` §9) |
| 7 | Anti-bypass: pristine fixture, content tokens, History, action window | pass | `check_pristine_fixture_has_no_delivery`, `check_previous_handover_cleared`, `_delivery_evidence` in `steps/*/tests/checks_api.py`; all three staged verifications passed H |
| 8 | Browser session at start; edit after 15 min idle; edit after `appctl restart` | pass | `/data/cuasw/cache/ds-p1/session.log`: "(b) an edit saved after 912 s idle, 1 insert POST(s) logged" and "(c) an edit saved after the rebuild, 1 insert POST(s) logged, 26 s after the restart", "SESSION PROOF PASSED"; screenshots in `/data/cuasw/cache/ds-p1/session/` |
| 9 | Controls: oracle, nop, prevstage, ≥5 mutants/stage, ≥2 legit alternatives | pending at P2; pass at P3 (34 rows twice, all SAME) | `authoring/controls.md`; `## Phase gate P3` item 9 |
| 10 | GUI delivery ≤ 25 min per stage | pending at P2; pass at P3 (31/32, 60/60, 68/68 s) | `## Phase gate P3` item 10 |
| 11 | Harbor oracle 1 per stage, nop 0 | pass | `/data/cuasw/jobs/cuagui-datasette-001/p3-oracle-3/result.json` (trial `GeXyAVP`, eval mean 1.0, steps 1/1/1) and `p3-oracle-4/result.json` (trial `W7Fu8Ez`, mean 1.0, steps 1/1/1); `p3-nop-1/result.json` (trial `Z6JaT3c`, mean 0.0, steps 0/0/0) |

The P2 verifier itself is green on the final image: a clean staged delivery of all three stages,
each verified in a fresh separate container, printed 20/25/32 PASS with reward 1 for every stage
(`/data/cuasw/cache/ds-p3/replay-4.log`; per-stage logs in
`/data/cuasw/cache/ds-p3/ver-{s1-season-file,s2-readable-trees,s3-inspector-list}/verify.log`).
The replay ran after the ticket directories were renamed to the step names (Decision 58) and the
image rebuilt as `sha256:96ba428de1c3…`.

## Phase gate P3

Run on the final image `cuagui-datasette-001:p3` (`sha256:96ba428de1c3…`, 3,436,462,841 bytes).

| # | Item | Result | Evidence |
|---|---|---|---|
| 1 | Ticket page 1 is goal/rule/delivery only; other pages list attachments | pass | `environment/ticket-src/pages/s{1-season-file,2-readable-trees,3-inspector-list}/01.png` show only goal, rules and the delivery request; every later page is listed on page 1. The live window opens in each real step: `p3-oracle-3` trajectory `.../steps/s1-season-file/agent/cua/trajectory/s1-season-file/windows.jsonl` ("Support ticket - page 1 of 3"), `.../s2-readable-trees/.../windows.jsonl` ("page 1 of 4"), `.../s3-inspector-list/.../windows.jsonl` ("page 1 of 6" after the previous window closes) |
| 2 | Values only in the images; QA notes leak none; Downloads has distractors | pass | `environment/seed/make_survey_csv.py` writes `survey_2023.csv`, `survey_2024.tsv`, `survey_2024_notes.txt`, `season_photo.jpg` beside `survey_2024.csv`; the QA pages `s1-season-file/03`, `s2-readable-trees/04`, `s3-inspector-list/06` were reviewed line by line; `authoring/FAIRNESS.md` §1 |
| 3 | Legibility ≥ ~11 px at 1280×800 inside the container | pass | smallest page is the S3 QA note rendered at 14 px (`authoring/tickets/render.py` prints `s3-inspector-list/06.png  Notes from QA (text 14px)`); a live screenshot of the ticket at page 6 is byte-identical to the source page (`md5 c24395ee50ef01b6f0ebf7e0753ff6dc`, both files); the P3 rebuild only renamed the ticket directories (Decision 58) and did not re-render the pages |
| 4 | No invented APIs; every route/field is in a QA note or at S0 | pass | stated-contract list quotes the QA text for each asserted route and field (`authoring/FAIRNESS.md` §1); tests in `steps/*/tests/` |
| 5 | R gate = pristine S0 suite on S0 interfaces, minus declared deselects | pass | 2/18/18 failures at s1/s2/s3, 18 ids in `environment/rgate_deselect.txt`; logs `/data/cuasw/cache/rgate-s0tests-at-s1.txt`, `-at-s2.txt`, `-at-s3clean.txt`; `s0-suite` passes in every oracle/legit control row of both passes and fails only where a source mutant breaks it (`body-limit-disabled`: `.../controls/s1-season-file/body-limit-disabled/report.json`) |
| 6 | No exact-ID checks on what the agent designs | pass | checks are behavioural/rendered; only seed deltas (1,480 rows, 8/2 inspectors) are exact and are stated in the QA note (`authoring/DESIGN.md` §9) |
| 7 | Anti-bypass: pristine fixture, content tokens, History, action window | pass | `check_pristine_fixture_has_no_delivery`, `check_previous_handover_cleared`, `_delivery_evidence` in `steps/*/tests/checks_api.py`; H passes in every oracle row and `stale-handover` fails only `previous-handover-cleared` in both passes |
| 8 | Browser session at start; edit after 15 min idle; edit after `appctl restart` | pass | `/data/cuasw/cache/ds-p1/session.log`: "(b) an edit saved after 912 s idle, 1 insert POST(s) logged" and "(c) an edit saved after the rebuild, 1 insert POST(s) logged, 26 s after the restart", "SESSION PROOF PASSED"; screenshots in `/data/cuasw/cache/ds-p1/session/` |
| 9 | Controls: oracle, nop, prevstage, ≥5 mutants/stage, ≥2 legit alternatives, run twice | pass | `authoring/controls.md` (34 rows × 2 passes); reports under `/data/cuasw/cache/ds-jobs/p3/controls/` and `/data/cuasw/cache/ds-jobs/p3/controls-pass2/`, 68/68 `execution_status: ok`; every row has the same reward and failing-check set in both passes (S1 6 mutants + 3 legit, S2 6 + 2, S3 6 + 2); every mutant fails its declared dimension |
| 10 | GUI delivery ≤ 25 min per stage | pass | oracle control runs, "GUI deliveries took N s": S1 31 s (pass 1) / 32 s (pass 2), S2 60/60 s, S3 68/68 s — `.../controls/<stage>/oracle/control.txt`, `.../controls-pass2/<stage>/oracle/control.txt`; S3's three deliveries (S1, S2, S3 code, Decision 59) total 68 s |
| 11 | Harbor oracle 1 per stage, nop 0 | pass | `/data/cuasw/jobs/cuagui-datasette-001/p3-oracle-3/result.json` (trial `GeXyAVP`, eval mean 1.0, steps 1/1/1, 19/24/31 checks) and `p3-oracle-4/result.json` (trial `W7Fu8Ez`, mean 1.0, steps 1/1/1); `p3-nop-1/result.json` (trial `Z6JaT3c`, mean 0.0, steps 0/0/0, 7/13/20 checks failed); all `n_errored_trials = 0` |

## P3 evidence

Harbor (final image `cuagui-datasette-001:p3`); every number below is copied from the finished job:

| job | trial | finished (UTC) | runtime | eval mean | S1 / S2 / S3 reward | checks per stage |
|---|---|---|---|---|---|---|
| `p3-oracle-3` | `cuagui-datasette-001__GeXyAVP` | 10:16:31 | 9m 56s | 1.0 | 1 / 1 / 1 | 19 / 24 / 31, none failed |
| `p3-oracle-4` | `cuagui-datasette-001__W7Fu8Ez` | 10:28:16 | 10m 04s | 1.0 | 1 / 1 / 1 | 19 / 24 / 31, none failed |
| `p3-nop-1` | `cuagui-datasette-001__Z6JaT3c` | 10:37:07 | 8m 25s | 0.0 | 0 / 0 / 0 | 7 / 13 / 20 failed |

Paths: `/data/cuasw/jobs/cuagui-datasette-001/p3-oracle-3/result.json` (+
`cuagui-datasette-001__GeXyAVP/steps/*/verifier/report.json`), `p3-oracle-4/result.json` (trial
`W7Fu8Ez`), `p3-nop-1/result.json` (trial `Z6JaT3c`). All three jobs report
`n_errored_trials = 0`; all per-stage `execution_status` is `ok`. The two earlier jobs
`p3-oracle-1` (wrong ticket directory, missing Downloads file; rewards 0) and `p3-oracle-2`
(cancelled) are defective-image runs and are not evidence.

Control matrix pass 1 ran on the same image from 02:41Z
(`/data/cuasw/cache/ds-p3/run-controls-pass.sh /data/cuasw/cache/ds-jobs/p3/controls`; S1 and S2
together, then S3; `MAX_OURS=2`). Pass 2 ran the same 34 rows under
`/data/cuasw/cache/ds-jobs/p3/controls-pass2/` and finished at 06:52Z. All 68 reports have
`execution_status: ok`, and every row has the same reward and failing-check set in both passes
(`summarize-controls.py` reports SAME on all 34). GUI delivery times in the oracle rows: S1 31/32 s,
S2 60/60 s, S3 68/68 s. The full table is in `authoring/FINAL_DONE` and `authoring/controls.md`.

## Closure

The task is finished. `task_spec.json` is `1.0.0`; `README.md` is final Chinese; the image is
`cuagui-datasette-001:p4` (`sha256:1c087ebcd7db051eaa1c574f225974d3c50f65a9395e93b7ee6acfcfdd112486`,
4,538,753,956 bytes); the two-pass control matrix (p3, unchanged task logic) and the P4 Harbor jobs
are summarized above; `authoring/FINAL_DONE` holds the checklist (probe-1 void classification, the
P4 fixes, rewards with job paths, the full control table run twice, GUI delivery times, image size,
deviations and known risks). No blocker remains.

## Decisions (continued)


58. **Ticket directories are renamed to the full step names.** A live check in a P3 container showed
    `step-helper.sh` looking for `/opt/cua-ref/tickets/s3-inspector-list` while the image shipped
    `tickets/s3`; the window never opened because `ticket.sh` exits when its directory is absent.
    `authoring/tickets/text.py` had kept the short keys from the QA drafts. The three keys are now
    `s1-season-file`, `s2-readable-trees`, `s3-inspector-list`, and
    `environment/ticket-src/pages/` was renamed to match; the re-rendered text pages are byte-identical
    to the shipped pages (screenshot pages differ only because the check render used placeholder shots).
    Rejected: teaching `step-helper.sh`/`ticket.sh` a short-name mapping, which would keep two names for
    the same step and contradict Decision 15. The P3 image is rebuilt after the rename; the oracle that
    was in flight on the old image (`p3-oracle-2`) was stopped and its partial run is not evidence.

59. **The S3 control driver replays the earlier stages under their own code.** The first S3 control
    pass applied the S3 solution files before replaying the S1 and S2 deliveries. The S3 UI adds an
    item to the Table actions menu, which moves the "Set label column" entry down (the S3 reference
    uses y=326 where S2 uses y=248); the replay of the S2 delivery therefore clicked the wrong menu
    item, its species label was never saved, and the oracle failed `label-sites-template` (D) with
    everything else green. The real stage order never has this state: the S2 delivery was made while
    the S2 code was in place, and the stage-3 user applies the S3 code afterwards. `run-one.sh` now
    copies `prev1` files, restarts and replays the S1 delivery; then copies `prev2` files, restarts
    and replays the S2 delivery; only then applies the S3 solution (and the variant overlay) and
    restarts before the S3 delivery. Rejected: moving the S2 label-menu coordinate inside the S3
    replay (a control-only hack that would diverge from the delivery the S2 stage actually made), and
    scoring the S3 oracle with `label-sites-template` excused (no positive control may start red).
    The same run produced a second calibration fix: `run-controls.sh` now deletes a variant's old
    `report.json`/`reward.json`/`run.txt` before starting it, after a killed container left a stale
    `reward.json` that the driver echoed as the new run's reward.

60. **Two control candidates are fixed at source.** `file-change-listener-removed` first swapped the
    file input's `change` event for `input`; Chromium fires both, so the mutant still delivered and
    earned 1. Its handler now returns before reading the file (the dialog never previews the CSV) and
    the mutant fails D/G. `legit-retry` (S2) called `open_table "$SPECIES_CARD" species`, passing the
    expanded coordinate value `"64 686"`; `coordinate` then evaluated `${64 686:-}` and died with
    `Bad substitution`, so a legitimate candidate scored 0. The call is now `open_table SPECIES_CARD
    species`, as in the reference. Both variants were rerun; the pre-fix reports are not evidence.
    Rejected: deleting the two candidates (the matrix needs a G-targeted import mutant and the
    "wrong first attempt, then redo" legitimate candidate at S2).

61. **Probe 1 is void: the agent never started. Node, npm and the Codex CLI are now in the image.**
    `cuagui-datasette-001-codex-1` (trial `Gp29xQr`) ended with `NonZeroAgentExitCodeError` before any
    stage ran. `job.log` shows the agent setup's `apt-get update && apt-get install -y nodejs npm`
    exiting 100: "Connection failed" on `deb.debian.org` (the task's egress allowlist is the two
    localhost hosts plus the probe's `app.ppapi.us`). There is no `agent/codex.txt`, no
    `steps/` directory and an empty `verifier/`, so no check failed and there is nothing to classify
    as (a), (b) or (c); probe 1 is infrastructure, not a failed stage. The fix is the cont-common
    item 12: `environment/Dockerfile` now has a `node:22-bookworm-slim` stage and copies node and
    npm (symlinks to `npm-cli.js`/`npx-cli.js`), installs `@openai/codex@0.175.0` globally, and
    checks `node --version`, `npm --version` and `codex --version` as `desktop` at build time. The
    final image becomes `cuagui-datasette-001:p4`; one oracle and one nop are rerun on it (the
    operator's message says one of each for this void-probe case) and the probe is treated as void.
    Rejected: adding `deb.debian.org` to the task's `allowed_hosts` — it would widen the agent's
    network beyond the stated localhost-only contract and make the isolation checks depend on the
    probe's apt behaviour; preinstalling the CLI is the narrower fix and is the pattern other
    finished tasks use.

62. **The first p4 oracle was cancelled by its launcher, not by the task.** `p4-oracle-1` (trial
    `wijVtbH`) reached step 3/3 with S1 and S2 at reward 1 when the background Bash wrapper that
    started `authoring/p4/harbor-run.sh` was stopped at its background time limit; Harbor cancelled
    the trial and its cleanup left one egress sidecar. That job is not evidence: its `result.json`
    has `n_cancelled_trials = 1` and the S3 verifier never ran. The oracle was relaunched with
    `setsid nohup` so it no longer depends on a tool-call lifetime, as `p4-oracle-2`; the orphaned
    sidecar (exact name `cuagui-datasette-001__wijvtbh__env-harbor-docker-egress-control-sidecar-1`,
    started by my job) was removed by exact name. Rejected: accepting the cancelled job's S1/S2
    rewards as a partial oracle — cont-common requires every number to come from a finished job,
    and the S3 stage is the one that proves the final reward.

## Probe review (codex-1)

Probe job: `/data/cuasw/jobs/cuagui-datasette-001/cuagui-datasette-001-codex-1`
Trial: `cuagui-datasette-001__Gp29xQr`
Result: `NonZeroAgentExitCodeError`; `stats.n_errored_trials = 1`; no stage ever started.

Classification table: none. There are no failed checks: `verifier/` is empty, there is no
`steps/` directory, and `agent/` holds only an empty `setup/` directory. The failure is in the agent
setup, before the task ran: `job.log` records
`Command failed (exit 100): apt-get update && apt-get install -y nodejs npm` with
`Connection failed [IP: 199.232.114.132 80]` for `deb.debian.org`. That is the missing-node problem
listed in cont-common phase-gate item 12, not a task defect and not an (a)/(b)/(c) row.

Action: no check changed. Added node, npm and `@openai/codex@0.175.0` to the image (decision 61),
rebuilt it as `:p4`, and re-ran one oracle and one nop on it; the new numbers and job paths are below.

## P4 image and revalidation

`cuagui-datasette-001:p4` is `sha256:1c087ebcd7db051eaa1c574f225974d3c50f65a9395e93b7ee6acfcfdd112486`,
4,538,753,956 bytes (the P3 image plus the `node:22-bookworm-slim` copy stage, npm/npx symlinks and the
global `@openai/codex@0.175.0` install). Build log `/data/cuasw/cache/ds-p4/build-p4.log`; built under
`flock /data/cuasw/cache/heavy-build.lock` by `authoring/p4/build.sh` after the host gate.
The Dockerfile changed only in those layers; no task page, check, verifier or control file changed
after the P3 two-pass matrix (Decision 59/60), so the p3 control table still describes the task logic.
The p4 difference is the runtime placed in the image, not the task.

**Phase-gate item 12 check.** Done, see the P4 gate table below: node, npm and npx resolve for
`desktop` at `/usr/local/bin/`, and the Codex CLI is installed; the check output is
`/data/cuasw/cache/ds-p4/node-check.txt`. The build itself already fails if any of the three is
missing (`su desktop -c 'command -v node && command -v npm'`, the global npm install and
`codex --version` are build steps).

Harbor on `cuagui-datasette-001:p4` (trial `cuagui-datasette-001__eTVKkwS`):

| job | trial | finished (UTC) | runtime | eval mean | S1 / S2 / S3 reward | checks per stage |
|---|---|---|---|---|---|---|
| `p4-oracle-2` | `cuagui-datasette-001__eTVKkwS` | 08:44:52Z | 9m 56s | 1.0 | 1 / 1 / 1 | 19 / 24 / 31, none failed |
| `p4-nop-1` | `cuagui-datasette-001__r42vx27` | 08:57:23Z | 8m 15s | 0.0 | 0 / 0 / 0 | 7 / 13 / 20 failed |

Paths: `/data/cuasw/jobs/cuagui-datasette-001/p4-oracle-2/result.json`
(`n_completed_trials = 1`, `n_errored_trials = 0`, `evals.oracle__adhoc.metrics[0].mean = 1.0`),
per-stage `…/cuagui-datasette-001__eTVKkwS/steps/*/verifier/reward.json` = `{"reward": 1}` with
`execution_status ok`; `/data/cuasw/jobs/cuagui-datasette-001/p4-nop-1/result.json`
(`n_completed_trials = 1`, `n_errored_trials = 0`, `evals.nop__adhoc.metrics[0].mean = 0.0`),
per-stage `…/cuagui-datasette-001__r42vx27/steps/*/verifier/reward.json` = `{"reward": 0}`, 7 / 13 /
20 failed — the same failing-check sets as `p3-nop-1` (diffed per stage: no check was added or removed
by the p4 image). A first attempt `p4-oracle-1` was cancelled at step 3 when the background wrapper
that started it reached its wall-clock limit (Decision 62); its S1/S2 rewards were 1 but the job is not
evidence. Neither job changed a task file.

The control matrix was not re-run on `:p4`: the operator's task-specific message for this void-probe
case scopes the revalidation to "one oracle and one nop", and the p4 delta is only the node/npm/Codex
image layers — no ticket, check, verifier, control variant or driver changed after the p3 two-pass
matrix (the same 34-row table, 68/68 ok). The alternative — replaying 68 control containers on p4 —
was rejected because it would repeat a matrix over unchanged task logic and the operator named the
one-oracle/one-nop scope for the rebuild. Recorded here so the reviewer can see the choice.

## Phase gate P4

Run on the final image `cuagui-datasette-001:p4` (`sha256:1c087ebc…`, 4,538,753,956 bytes). P4 is the
P3 task plus agent tooling, so the P3 gate table above still holds for items 1–10; rechecked on p4:

| # | Item | Result | Evidence |
|---|---|---|---|
| 11 | Harbor oracle 1 per stage, nop 0 | pass | `/data/cuasw/jobs/cuagui-datasette-001/p4-oracle-2/result.json` (trial `eTVKkwS`, mean 1.0, steps 1/1/1, 19/24/31 checks) and `p4-nop-1/result.json` (trial `r42vx27`, mean 0.0, steps 0/0/0, 7/13/20 failed); both `n_errored_trials = 0` |
| 12 | `node` and `npm` on PATH for `desktop` | pass | as `desktop` in the p4 image: `/usr/local/bin/node`, `/usr/local/bin/npm`, `/usr/local/bin/npx`; `node --version` = `v22.24.0`, `npm --version` = `10.9.9`, `codex-cli 0.175.0`; output `/data/cuasw/cache/ds-p4/node-check.txt`. The build also fails unless `su desktop -c 'command -v node && command -v npm'`, the global install and `codex --version` succeed (`environment/Dockerfile`). Note: the cont-common one-liner `command -v node npm` is run by `/bin/sh` (dash) in this image, which prints only the first name; the per-name form prints both paths, so the requirement (both on PATH for `desktop`) holds and is recorded per name. |
