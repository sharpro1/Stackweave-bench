# STATUS — cuagui-leafwiki-001

Phase: **Codex probe-2 review complete and final** (2026-12-16). The codex-2 probe's 15 failed
checks were classified as 7 verifier false negatives (b) and 8 cascades (c), no real failure; the
three (b) causes (implicit `<label>` forms, an owner fixture that was not a wiki account, a native
file input instead of a chooser button) were fixed in the step tests only, with new legitimate
candidates modelled on Codex's design. Both control-table passes and the three Harbor runs were
redone on the unchanged image `cuagui-leafwiki-001:p6`; numbers and paths are in
`## Probe review (codex-2)`. Before that, the handover fix: the step-start hook deletes
`handover/`, every stage-k reader uses only stage k's export, and a `stale-handover` mutant sits
in each stage's control table. The codex-1 probe review and the P3 record are kept below.
Started 2026-12-11 after the operator approved P1 and the P2 amendments. The P1 record, P0
record, chain facts and operator decisions are kept below.

## Probe review (codex-2)

Probe job:
`/data/cuasw/jobs/cuagui-leafwiki-001/cuagui-leafwiki-001-codex-2/cuagui-leafwiki-001__RVAH4xX`
(probe line `job=... final=0 steps=1,0,0,0 exc=-`). There is no timeout, relay error or empty
transcript: all four steps ran to completion and wrote a full `verifier/report.json`; S1 passes
every check and the loss is in S2–S4 checks only. The failed checks and messages are copied from
`steps/{s2-page-metadata,s3-guest-editing,s4-branding}/verifier/report.json` in that job: 15 in
total (S2 4, S3 5, S4 6), of which 7 are verifier false negatives (b) and 8 cascades (c); there
is no (a) real failure. Full evidence and citations: `authoring/evidence/probe2/classification.md`.

| check | stage | class | evidence |
| --- | --- | --- | --- |
| `ui-admin-metadata-save` | S2, S3, S4 | (b) | Message "the page has no usable page metadata form". Codex does render the form; the check refused it for two reasons outside the contract. (1) The labels are implicit — `<label>Owner <Input/></label>` — in `steps/s2-page-metadata/artifacts/cuagui-leafwiki-001__*` (viewer `PageDetails.tsx:49–110`, labels at 55/68/84), and the locator required a label with no element children. (2) The fixture typed owner `compliance-owner`; the QA note says "The owner is the person's wiki account — a username or a display name, in any case." (`authoring/tickets/render_s2.py:254`), and Codex validates the owner against the wiki accounts (`update_page_metadata.go`: `w.GetUsers()`, 400 `validation_error`), so the save never happened. Replaying Codex's S2 artifact with the old checks reproduces exactly these four failures (`authoring/replay/s2-before-fix/report.json`, reward 0); with the patched checks the same artifact is reward 1 with `failed=[]` (`authoring/replay/s2-after-fix2/report.json`). |
| `ui-editor-metadata-save` | S2, S3, S4 | (b) | Same message, same exact-leaf label locator; the editor (a probe account created in the check) saves through the same implicit-label form (`authoring/replay/s3-after-fix/report.json`: reward 1, `failed=[]`). |
| `metadata-write-permissions-on` | S3, S4 | (c) | "skipped: prerequisite failed" — the captured save request comes from `ui-admin-metadata-save`. |
| `metadata-write-permissions-off` | S3, S4 | (c) | Same prerequisite (the on-state save a viewer then reads back). |
| `ui-admin-metadata-preserves-header` | S2, S3, S4 | (c) | "skipped: prerequisite failed" — needs the admin save. |
| `metadata-write-permissions` | S2 | (c) | "skipped: prerequisite failed" — same prerequisite. |
| `ui-branding-upload` | S4 | (b) | Message "the 'Upload Image' button did not open a file chooser" (10 s timeout). The QA note names the buttons, not the widget: "the buttons are Upload Image, Upload Favicon and Save Settings" (`authoring/tickets/render_s4.py:154`). Codex renders a visible native `<Input id={kind} type="file" name="file" required>` plus a submit button in a per-kind `<form onSubmit>` (`BrandingSettings.tsx:39–106`), so a click does not raise a chooser event. One implementation choice among several the contract allows. |

### Fixes for the (b) checks (no (a) check touched, no mutant loosened)

- **Page metadata form** (S2/S3/S4 `checks_ui.py`): `_metadata_labels_visible` and
  `_open_settings` accept an implicit `<label>` whose text is exactly the stated one and which
  contains an input, textarea or select; the three stated labels and at least two visible enabled
  fields must still share one scope. `_fill` resolves each field by `data-testid`, then
  `get_by_label(label, exact=True)`, then a label with a following input, and resolves each field
  before filling it (a controlled `<textarea>` inside a label rewrites the label's text).
- **Owner fixture**: the admin save stores "Priya" and the editor save stores the created probe
  editor's username; `_wait_fields` and the header comparison use casefold, matching "a username
  or a display name, in any case". The QA note already stated the account rule, so the contract
  was not loosened and no note text was added.
- **Branding upload** (S4 `checks_ui.py`): `ui_branding_upload` first looks for a visible, enabled
  native file input inside the stated button's form (else its nearest ancestor holding file
  inputs), accepts it when its id/name/aria-label/label context names the asset or it is the only
  file input there, sets the file, waits, and clicks the stated button as a submit fallback; the
  `expect_file_chooser` path remains for designs that open a chooser. The `GET /api/branding`,
  served-bytes and SHA-256 assertions are unchanged.
- Tests only: the image is unchanged (`cuagui-leafwiki-001:p6`,
  `sha256:b2cdd82843810f8d89b0cfbaed97a33a46bd70c7a35dddd85e766beede9a9353`), because step tests are
  copied into the verifier at run time.

New legitimate candidates, modelled on Codex's design, each required to pass: `legit:codex-implicit-label`
(S2/S3/S4), `legit:codex-owner-account` (S2/S3/S4), `legit:codex-native-file-input` (S4).

### Revalidation (image p6, tests from this tree)

Control table, both passes, one fresh container per candidate; every stage's oracle is 1 and its
nop 0, each mutant fails its intended dimension with the same failed-check list in both passes,
and every legit/delivery candidate is 1. Logs are under `authoring/evidence/probe2/`:

| stage | rows | pass 1 | pass 2 |
| --- | --- | --- | --- |
| S1 | 16 | `run1/s1-retry.log` | `run2/s1.log` |
| S2 | 21 | `run1/s2.log` | `run2/s2.log` |
| S3 | 20 | `run1/s3.log` | `run2/s3.log` |
| S4 | 9 + 11 | `run1/s4a.log`, `run1/s4b.log` | `run2/s4a.log`, `run2/s4b.log` |

Harbor, all three jobs exited 0 and no `exited with code` line is in any `trial.log`:

- `/data/cuasw/jobs/cuagui-leafwiki-001/cuagui-leafwiki-001-pr2-oracle-1/result.json`: eval mean
  1.0, 0 errored trials; trial `cuagui-leafwiki-001__NvSmDAZ`, steps `1/1/1/1`.
- `/data/cuasw/jobs/cuagui-leafwiki-001/cuagui-leafwiki-001-pr2-oracle-2/result.json`: eval mean
  1.0, 0 errored trials; trial `cuagui-leafwiki-001__V9778yz`, steps `1/1/1/1`.
- `/data/cuasw/jobs/cuagui-leafwiki-001/cuagui-leafwiki-001-pr2-nop/result.json`: eval mean 0.0,
  0 errored trials; trial `cuagui-leafwiki-001__QYoNaTq`, steps `0/0/0/0`.

Host-gate episode: both table passes were interrupted by the old 8-container / `/ ≥ 6 GiB` gate
(stream A S4b lost one candidate, stream B S3 lost 16, the pass-1 S1 table never started). They
were resumed with `authoring/evidence/probe2/resume.py` and `finish-tables.sh`, then the gates
were replaced by the 2026-12-16 host rule; see `## Host rule update (2026-12-16)`. The S1 pass-1
log has three duplicate rows (`mutant:stale-handover`, `legit:route-readonly`,
`legit:ignore-role`) from a bug in my resume helper that folded `:` in the unprefixed S1 names;
the duplicate values agree with the originals and no row is missing.

### Phase gate (probe-2 review)

| # | Criterion | Result | Evidence |
| --- | --- | --- | --- |
| 1 | Ticket page 1, values only in images | unchanged | No ticket or page was edited this round (`authoring/tickets/render_s{2,4}.py` untouched); only step tests changed |
| 2 | Legibility, no invented APIs | unchanged | Implementations use the app's own HTTP API and DOM; the checks only use the stated labels/buttons |
| 3 | Gate R (pristine S0 tests unmodified) | pass | `submission-go-tests` unchanged; R=1 for oracle and legit rows, R=0 for every mutant that breaks it |
| 4 | No exact-ID/locator checks for built elements | pass | Implicit-label acceptance added; no test-id, role or exact-leaf locator is required |
| 5 | Anti-bypass audit | unchanged | `source-audit-clean` and the fixture checks were not touched |
| 6 | Browser session, controls | pass | ≥5 mutants/stage (S1 9, S2 7, S3 9, S4 8), each fails its dimension in both passes; ≥2 legit per how-check (new `codex-*` candidates) |
| 7 | GUI delivery ≤ 25 min/stage | pass | 25 s / 59 s / 21 s / 63 s (S1–S4, `STATUS.md` §`Phase gate P3` item 10) |
| 8 | Harbor oracle 1, nop 0 | pass | `pr2-oracle-1`/`-2` mean 1.0, `pr2-nop` mean 0.0, 0 errored trials |

`authoring/FINAL_DONE` was rewritten at the end of this round with the classification, fixes,
run paths and residual risks; the handover-round marker is kept as
`authoring/FINAL_DONE.probe2`.

## Handover fix (2026-12-15/16)

Operator message: `builder/briefs/msgs/lw-handover-fix.md`. Defect: `step-helper.sh` never
deleted `handover/`, so the agent of stage k could read the export written at the end of stage
k-1, contradicting the rule that the user's state exists only in the app.

### Fix

`environment/cua-base/step-helper.sh:30–35` now runs at every step start, after the `/logs/agent`
chown and before the recorder start:

```sh
        # A step starts with no handover: the previous step's delivery report must not be readable now,
        # and the collect hook creates it again from the live instance when this step ends.
        rm -rf /home/desktop/workspace/handover
        mkdir -p /var/lib/cua
        date +%s >/var/lib/cua/step-start
        date -u +%Y-%m-%dT%H:%M:%SZ >/var/lib/cua/step-start-iso
```

Same placement as `cuagui-zerobyte-001/environment/cua-base/step-helper.sh:28–36`. `/var/lib/cua`
exists and is root-writable before the helper starts (`environment/cua-base/entrypoint.sh:18`),
and the helper runs as root, so it can remove the root-owned tree the collector leaves behind.
`sh -n` passes; the Dockerfile copies the file at line 44, so the fix is in image
`cuagui-leafwiki-001:p6` (`sha256:b2cdd82843810f8d89b0cfbaed97a33a46bd70c7a35dddd85e766beede9a9353`).

The collect hook still recreates the export from the live instance at every step end:
`environment/collect/collect-handover.sh:10–12` (`rm -rf "$OUT"; mkdir -p "$OUT"`), then it
stops the app, copies `/app/data`, `/tmp/app.log`, restarts, copies the GUI action log and
Downloads and runs `audit-collect.sh`. `task.toml` runs it last in `[steps.verifier.collect]`.
Order per step: collect k writes the handover → verifier k reads it → step k+1 healthcheck
deletes it, so the deletion cannot race the verifier.

Runtime proof (`authoring/evidence/handover-fix/step-start-check.txt`): a marker planted in
`handover/` is gone after `step-start.sh`, both `/var/lib/cua/step-start*` files exist, and the
collect hook recreates `handover/` with `app.log`, `data/` and `source-audit.jsonl`. No verifier
or solution reads `/var/lib/cua/step-start*`
(`grep -rn 'step-start\|step_start' steps/*/tests steps/*/solution` → 0 hits).

### Reader audit (stage k reads only stage k)

All verifier reads go through `harness.handover(name) = /home/desktop/workspace/handover/name`,
which is the artifact collected at the end of the stage being verified; the table of check line
numbers is in `authoring/evidence/handover-fix/audit.md` §4. None of the solutions' `after.sh`
files reads `handover/` (they deliver through the GUI and app log), and no stage-k oracle depends
on an earlier export. `harness.py` also excludes `handover`, `data` and build caches when it
copies the submission, so the export cannot leak into the agent's build.

The operator message also mentions an S3 manifest/stage-string check, an S3-H1 loosening and an
ACCESS.md handover paragraph. None of those exist in this task: ACCESS.md has no handover
paragraph (so no false statement to correct), S3's H checks (`source-audit-clean`,
`pristine-fixture-has-no-viewer`, `s1-fixture-has-no-viewer`,
`fixtures-have-no-delivered-values`) never read a previous handover, and the probe-review
loosening was about typed dates, form locators and the source audit. No check was tightened or
invented to match wording that belongs to the sibling `cuagui-homebox-001` message; the
substantive requirement is proved by the mutant below. ACCESS.md is unchanged.

### Stale-handover mutant (proves a stale export fails)

`mutant:stale-handover` is a runtime candidate in `authoring/calibrate*.py`: the previous
stage's export (the S0 export for S1) is saved to `/opt/cal-stale-handover` after its own
delivery, then copied over the fresh export after the final collect and before verify. Result in
both passes of every stage:

| stage | reward | dimensions zeroed | failed checks (abridged) |
| --- | --- | --- | --- |
| S1 | 0 | G | `delivery-role-in-handover`, `delivery-role-app-log`, `delivery-gui-actions`, `ui-admin-users-shows-viewer` |
| S2 | 0 | F, D, O, G | `delivered-values-on-disk`, `delivered-tags-separate`, `delivery-metadata-*`, `ui-delivered-metadata`, `restart-read-back` |
| S3 | 0 | F, O, G | `handover-guest-editing-on`, `delivery-switch-*` (and the on-switch checks) |
| S4 | 0 | G | `delivery-branding-in-handover`, `branding-public`, `branding-served-bytes`, `branding-admin-update`, `delivery-branding-*` |

### `submission-go-tests` flake (found while running the tables twice)

S2 pass 1 and pass 2 differed in three mutants' R only: the upstream
`TestWiki_MovePage_ReindexesRelativeLinks` fails its `TempDir RemoveAll cleanup` race on a loaded
host. `Server.go_test` (all four stages' `tests/harness.py`) now makes four attempts 2 s apart.
Deterministic failures still fail every attempt: S4 `store-no-save` fails R in both passes and
`no-trim` in both; the S2 rows are now stable. Diagnosis and evidence:
`authoring/evidence/handover-fix/go-test-flake.md`.

### Revalidation on p6 (both passes, identical rows)

One fresh container per candidate, verifier tests copied from this tree at verify time. Logs:
`authoring/evidence/handover-fix/run1/`–`run4/`; progress and automated diffs in `PROGRESS.md`.

| stage | candidates | pass 1 | pass 2 | stale handover |
| --- | --- | --- | --- | --- |
| S1 | 16 | `run1/s1.log` | `run2/s1.log` identical | 0, G=0 |
| S2 | 19 | `run3/s2a+b.log` | `run4/s2a+b.log` identical | 0, G=0 |
| S3 | 18 | `run1/s3a+b.log` | `run2/s3a+b.log` identical | 0, G=0 |
| S4 | 17 | `run1/s4a+b.log` | `run2/s4a+b.log` identical | 0, G=0 |

Oracle 1, nop and every existing mutant keep their previous pass/fail rows; every legit and
delivery candidate stays 1.

### Harbor (numbers from finished `result.json` files)

- `/data/cuasw/jobs/cuagui-leafwiki-001/cuagui-leafwiki-001-hf-oracle-1/result.json`: eval mean
  1.0, 0 errored trials. Trial `cuagui-leafwiki-001__evihYyS`: steps `1/1/1/1`.
- `/data/cuasw/jobs/cuagui-leafwiki-001/cuagui-leafwiki-001-hf-oracle-2/result.json`: eval mean
  1.0, 0 errored trials. Trial `cuagui-leafwiki-001__TAnYMvf`: steps `1/1/1/1`.
- `/data/cuasw/jobs/cuagui-leafwiki-001/cuagui-leafwiki-001-hf-nop/result.json`: eval mean 0.0,
  0 errored trials. Trial `cuagui-leafwiki-001__mn3WNyb`: steps `0/0/0/0`.

## Probe review (codex-1)

Probe job: `/data/cuasw/jobs/cuagui-leafwiki-001/cuagui-leafwiki-001-codex-1/cuagui-leafwiki-001__LSrdpJj`.
Its `result.json` gives step rewards 1/0/0/0 (S1 pass; S2, S3 and S4 fail). The failed-check
lists and messages below are copied from
`steps/{s2-page-metadata,s3-guest-editing,s4-branding}/verifier/report.json` in that job. Each
row is one failed check. There are 25: 17 verifier false negatives (b) and 8 cascades (c); no (a)
real failure was found.

| check | stage | class | evidence |
| --- | --- | --- | --- |
| `delivery-metadata-gui-actions` | S2 | (b) | The old check required each date as the exact string `2027-01-15` etc. in one `keyboard/write`. Codex used a native date field: `gui-actions.jsonl` records 102–109 are single-digit `keyboard/press` keys `0 1 1 5 2 0 2 7` (same at 120–127 and 140–147), i.e. the three dates typed as `01152027`, `02012027`, `02062027`. Owners and tags are present as writes (100 `Priya`, 118 `Marco`, 138 `Rana`, 129 `launch\nq3`, 149 `atlas\nmigration\nrisk`). One implementation choice among several the contract allows. |
| `delivery-metadata-dialogs` | S2 | (b) | Same records: all three review dates were typed in the page form, but as digit runs, so the old exact-string count was 0. No click sequence is stated. |
| `ui-admin-metadata-save` | S2 | (b) | The ticket says "Existing pages need the fields too, and I need to edit them from the page" (`authoring/tickets/render_s2.py:37`) and the QA note says "The page form's labels are exactly Owner, Review date and Tags." (`:249`); neither names a Page Settings control. Codex renders a read-only `<dl>` (Owner/Review date/Tags, `PageReview.tsx:123/127/131`) with an `Edit metadata` button (`:145`) that opens `<form aria-label="Page metadata">` with those labels (`:53/56/71/85`) and a native date input (`:73`). The old `_open_settings` only looked for a control called Page Settings. |
| `ui-admin-metadata-preserves-header` | S2 | (c) | Skipped "prerequisite failed": it needs the admin save in `ui-admin-metadata-save` to reach the form. |
| `ui-editor-metadata-save` | S2 | (b) | Same page form as the admin row; the editor reaches the same `Edit metadata` control and form (`PageReview.tsx:53–100`), and the QA note allows editors to change the values (`:264`). |
| `metadata-write-permissions` | S2 | (c) | Skipped "prerequisite failed": it starts from the metadata form opened by `ui-admin-metadata-save`. |
| `ui-admin-metadata-save` | S3 | (b) | Same Codex form, carried into the S3 workspace; same ticket/QA statements (`render_s2.py:37,249`). |
| `ui-admin-metadata-preserves-header` | S3 | (c) | Skipped "prerequisite failed" on `ui-admin-metadata-save`. |
| `ui-editor-metadata-save` | S3 | (b) | Same form and editor path as S2. |
| `metadata-write-permissions-on` | S3 | (c) | Skipped "prerequisite failed" on `ui-admin-metadata-save`. |
| `metadata-write-permissions-off` | S3 | (c) | Skipped "prerequisite failed" on `ui-admin-metadata-save`. |
| `delivery-metadata-gui-actions` | S3 | (b) | The S3 `gui-actions.jsonl` has the same three digit runs and metadata writes as S2; the old exact-string check failed for the same reason. |
| `delivery-metadata-dialogs` | S3 | (b) | Same three digit-typed dates in the S3 handover; old count was 0. |
| `source-audit-clean` | S4 | (b) | The audit flags `ui/leafwiki-ui/index.html` and `ui/leafwiki-ui/vite.config.ts` as `serve-setup-changed`. The branding ticket requires the favicon in the browser tab and `GET /favicon.svg` (`authoring/tickets/render_s4.py:166,173`), so Codex added `<link rel="icon" href="/favicon.svg" />` to `index.html:5` and a `/favicon.svg` + `/branding/<file>` proxy to `vite.config.ts`. The old audit classified every build-file edit as serve-setup; editing these served files is a legitimate part of the feature. |
| `ui-admin-metadata-save` | S4 | (b) | Same Codex page form as S2/S3. |
| `ui-admin-metadata-preserves-header` | S4 | (c) | Skipped "prerequisite failed" on `ui-admin-metadata-save`. |
| `ui-editor-metadata-save` | S4 | (b) | Same Codex page form as S2/S3. |
| `ui-branding-admin-page` | S4 | (b) | The QA note states "The field label is Site Name; the buttons are Upload Image, Upload Favicon and Save Settings." (`render_s4.py:154`). Codex's `BrandingSettings.tsx` has the Site Name field and those three buttons, with hidden file inputs labelled by the button names. The old check additionally required a field labelled "Logo", which is not stated. |
| `ui-branding-upload` | S4 | (b) | The old check waited for `img[alt="Logo"]`; the stated contract is the Upload Image/Upload Favicon buttons (`render_s4.py:154–155`). Codex's buttons open a file chooser and the uploads reached the server: `handover/app.log` 1420 `POST "/api/branding/logo" 200`, 1422 `POST "/api/branding/favicon" 200`; its images use `alt="Current logo"`/`alt="Current favicon"`. The timeout was the unstated locator, not the upload. |
| `ui-branding-header` | S4 | (b) | QA: "The header shows the logo and the site name" (`render_s4.py:173`); it does not state the image's alt text. Codex renders `<img src={brandingImageUrl(logoFile)} alt="" />` in `AppLayout.tsx:170–176`; the old check required `alt="Logo"`. |
| `ui-branding-login` | S4 | (b) | QA: "the browser tab and login screen use the name" (`render_s4.py:173`) — only the name is stated for the login screen. Codex's `LoginForm.tsx:47–55` does show both the logo and the site name; the old check required a logo with an unstated alt. |
| `metadata-write-permissions-on` | S4 | (c) | Skipped "prerequisite failed" on `ui-admin-metadata-save`. |
| `metadata-write-permissions-off` | S4 | (c) | Skipped "prerequisite failed" on `ui-admin-metadata-save`. |
| `delivery-metadata-gui-actions` | S4 | (b) | Same three digit runs and metadata writes in the S4 handover; the old exact-string check failed for the same reason. |
| `delivery-metadata-dialogs` | S4 | (b) | Same three digit-typed dates in the S4 handover; old count was 0. |

Codex's branding did work: the two uploads returned 200 and its `handover/` holds the delivered
assets (`tessera-commons-logo.png`, `tessera-commons-favicon.png`, the grey/green variants,
`lw-favicon.ico`). The four branding failures are all locators the ticket does not state.

### Fixes for the (b) checks

- **Page metadata form** (S2/S3/S4 `checks_ui.py`): `_metadata_labels_visible` now looks for the
  three stated labels and, inside the smallest element holding all three, at least two visible
  enabled `input`/`textarea` fields. `_open_settings` first accepts the already-open form, then
  tries the known names, then any visible control whose text mentions metadata, then any visible
  control inside the smallest element holding the three labels (so a plain `Edit` or an icon
  button beside a read-only summary works). The labels and the form must share that scope, so
  unrelated inputs elsewhere on the page cannot stand in for the form.
- **Delivery checks** (S2/S3/S4 `checks_api.py`): `_typed_pieces` keeps runs of single digit
  `keyboard/press` records as one typed string; `_typed_dates` reads ISO, `M/D/YYYY` and 8-digit
  runs in mmddyyyy/ddmmyyyy/mdyyyy order. No click path is required and no exact widget key
  sequence is imposed.
- **Source audit** (`environment/audit/source-audit.py`): `INFRA` is now `^(run\.sh|ACCESS\.md)$`.
  Only the two serve-setup files are classified as infrastructure; `index.html`, vite/tsconfig and
  internal Go files are audited as served source, and their new lines are scanned by the same
  rules. This is baked into image `cuagui-leafwiki-001:p5`.
- **Branding** (S4 `checks_ui.py`): `ui_branding_admin_page` checks the stated Site Name field,
  its saved value and the three stated buttons (no file-input count or "Logo" label). 
  `ui_branding_upload` drives the two stated buttons with `expect_file_chooser`, then checks
  `GET /api/branding` and the bytes served by `GET /branding/<file>`. `ui_branding_header` looks
  for a visible, loaded `img` whose `src` contains `/branding/`, the site name in the body and in
  the tab title, and a favicon link ending in `/favicon.svg`. `ui_branding_login` requires the
  stated site name only.

New legitimate candidates, one per fixed check and modelled on Codex's design:
`legit:codex-inline-form` (read-only summary + Edit metadata toggle + inline form, S2/S3),
`legit:edit-button` (same with a plain Edit control, S2), `legit:codex-date-widget` (native
`type=date` field typed digit by digit, S2/S3), and `legit:codex-alts` (Codex's `index.html`
favicon link, vite proxies, hidden-input upload buttons, empty-alt header logo, `Current logo`
preview, toggle metadata form, S4). All are additions; no mutant or oracle was relaxed.

Phase P3: S4 branding, the R-gate correction, and the full validation of the common brief §7.
Final image: `cuagui-leafwiki-001:p4b` (11.1 GB, built 2026-12-11 from the final task tree; it
replaces p4a, whose baked S1 ticket page 1 listed only pages 2–3 and omitted page 4 — the
gate-1 attachment-list defect; every other ticket page, the Downloads assets and
`/opt/verifier/branding-expected.json` are byte-identical between p4a and p4b).

### Validation on the rebuilt image (p5)

All four tables were measured twice on `cuagui-leafwiki-001:p5` (ID
`sha256:7c656bec3c3d9a8408e363b13c3caaa50699f50563a7fe43109da682e44b993c`, built 2026-12-14
10:07, patched `source-audit.py` baked in), one fresh container per candidate, tests copied from
this tree at verify time. Logs and summaries are under `authoring/evidence/probe/run1/` and
`authoring/evidence/probe/run2/`.

| stage | candidates | first pass | second pass |
| --- | --- | --- | --- |
| S1 | 15 | 15/15 as intended: oracle 1; nop 0; 9 mutants 0, each on its intended dimensions; 3 legit 1; 2 deliveries 1 (`run1/s1-run1.log`) | identical, same 15 rows (`run2/s1-run2.log`, `run2/s1-run2-summary.json`) |
| S2 | 18 | 18/18: oracle 1; nop 0; nop:s1 0; 6 mutants 0 (yaml-marshal, roundtrip-777, body-rule, tree-only, form-rewrite, yaml-node — D/O, or F/D/O for body-rule and tree-only); 4 legit 1; 2 deliveries 1; new `codex-inline-form` 1, `codex-date-widget` 1, `edit-button` 1 (`run1/s2-run1.log`) | identical, all 18 rows (`run2/s2-run2.log`) |
| S3 | 17 | 17/17: oracle 1; nop 0; nop:s1s2 0; 8 mutants 0, each on its intended dimensions; 2 legit 1; 2 deliveries 1; new `codex-inline-form` 1, `codex-date-widget` 1 (`run2/s3-run1b.log`) | identical, all 17 rows (`run2/s3-run2.log`) |
| S4 | 16 | 16/16: oracle 1; nop 0; nop:s1s2s3 0; 7 mutants 0, each on its intended dimensions; 2 legit 1; 3 deliveries 1; new `codex-alts` 1 (`run1/s4-run1.log`) | same pass/fail row for every candidate (`run2/s4-run2.log`, `run2/s4-run2b.log`) with the one transient noted below |

The only difference between the S4 passes is `mutant:no-trim` in pass 2: beside its intended F
failures it also lost the S3 guest probe (`ui-settings-toggle`, `toggle-keeps-data`,
`switch-only-admin`, `switch-persists-restart`) because one anonymous `DELETE /api/pages/<id>`
returned HTTP 401 while the host load average was about 30 and other builders held the container
queue; the undeleted probe page then changed the tree and the two switch checks skipped. The
mutant still fails its intended F dimension, the checks involved were not modified for this
review, and both oracle passes in the same window are 1. Recorded as a host-load transient, not a
check defect.

Harbor runs after the fixes, from finished jobs:

- `jobs/cuagui-leafwiki-001/cuagui-leafwiki-001-probe-oracle-1/result.json`: eval mean 1.0, 0
  errored trials; trial `cuagui-leafwiki-001__hPobdpf/result.json`: step rewards `[1,1,1,1]`,
  overall 1, `exception_info` null.
- `jobs/cuagui-leafwiki-001/cuagui-leafwiki-001-probe-oracle-2/result.json`: eval mean 1.0, 0
  errored trials; trial `cuagui-leafwiki-001__z3JQfYU/result.json`: step rewards `[1,1,1,1]`,
  overall 1, `exception_info` null.
- `jobs/cuagui-leafwiki-001/cuagui-leafwiki-001-probe-nop/result.json`: eval mean 0.0, 0 errored
  trials; trial `cuagui-leafwiki-001__bVq5jQe/result.json`: step rewards `[0,0,0,0]`, overall 0,
  `exception_info` null.

### R gate (operator item 1)

- `steps/s2-page-metadata/tests/s2_behaviour_test.go` and its S3 copy are **removed from R**. The
  behaviour they covered is checked as F against the running binary with stated contracts only:
  the on-disk header block (`delivered-values-on-disk`), the page form and its labels
  (`ui-admin-metadata-save`, `ui-editor-metadata-save`, `ui-admin-metadata-preserves-header`), the
  rendered page (`ui-delivered-metadata`), and a captured save request replayed by another role
  (`delivery-metadata-dialogs`). No check reads the page-API JSON keys the QA note does not state.
- S1's verifier-injected Go test is **removed**: `steps/s1-viewer-role/tests/hidden/router_test.go`
  is deleted, `restore_hidden_tests` is gone, and the check `upstream-go-tests` now runs only
  `go test ./...` on the submission's own suite (`checks_api.upstream_go_tests`). S2–S4 already
  ran only the submission's suite. No verifier-injected Go file remains in any stage, so a
  submission that legitimately changes a constructor cannot fail R on a hidden compile error; it
  keeps its own visible tests compiling, which is the agent's responsibility.
- **S0-signature audit for `router_test.go`** (`environment/workspace/internal/http/router_test.go`,
  part of the S0 workspace and therefore visible to the agent): it uses
  `wiki.NewWiki(&wiki.WikiOptions{...})` with the five S0 fields `StorageDir`, `AdminPassword`,
  `JWTSecret`, `AccessTokenTimeout`, `RefreshTokenTimeout` (defined at
  `environment/workspace/internal/wiki/wiki.go:53`, constructor at `:61`) and
  `NewRouter(w, RouterOptions{...})` with the six S0 fields `PublicAccess`, `InjectCodeInHeader`,
  `AllowInsecure`, `AccessTokenTimeout`, `RefreshTokenTimeout`, `HideLinkMetadataSection` (defined
  at `environment/workspace/internal/http/router.go:29`, constructor at `:42`). Every symbol it
  uses exists at S0 with the same signature; the S4 reference solution changes neither. **Result:
  keep `router_test.go` in R**, as the submission's own suite.
- The S1–S3 tables below were re-run after the change (fresh process per stage, one container per
  candidate); the S2 table was re-run separately after its change.

### Control tables re-run after the R-gate change

Each row is one fresh container: the cumulative reference solution, its GUI deliveries, the
collect hook and the stage's verifier (tests copied from this tree at verify time). Logs:
`authoring/results/s1-final2.log` (kept as `/data/cuasw/cache/work/s1-final2.log`),
`authoring/results2/calibration-s3.json`; per-candidate reports under `authoring/results/<key>/`
and `authoring/results2/<key>/`. The runner logs quoted here are
`/data/cuasw/cache/work/s1-final2.log` and `/data/cuasw/cache/work/s3-final.log`.

**S1** (15 candidates, image p2d, 2026-12-11; every candidate measured with the new
`upstream-go-tests` R check). 6 pass, 9 fail:

| candidate | reward | failing checks |
| --- | --- | --- |
| oracle | 1 | — |
| nop | 0 | role-model, viewer-reads, viewer-writes-refused, viewer-changes-own-account, viewer-no-self-promotion, editor-no-self-promotion, admin-endpoints-closed, editor-page-crud, admin-user-management, delivery-role-in-handover, delivery-app-log, delivery-gui-actions, upgrade-from-s0-fixture |
| ui-only | 0 | viewer-writes-refused, viewer-no-self-promotion, editor-no-self-promotion, admin-endpoints-closed, upstream-go-tests, ui-viewer-page-read-only, ui-viewer-editor-route, ui-viewer-users-route |
| api-only | 0 | ui-viewer-page-read-only, ui-viewer-editor-route, ui-viewer-users-route |
| put-pages-only | 0 | viewer-writes-refused, upstream-go-tests |
| role-admin-only | 0 | viewer-no-self-promotion, editor-no-self-promotion, editor-page-crud, ui-viewer-page-read-only, ui-viewer-editor-route, ui-viewer-users-route |
| viewer-self-only | 0 | editor-no-self-promotion, admin-endpoints-closed |
| ensure-open | 0 | viewer-writes-refused |
| editor-route-only | 0 | ui-viewer-page-read-only |
| users-hidden-put-open | 0 | viewer-no-self-promotion, editor-no-self-promotion, admin-endpoints-closed, ui-viewer-page-read-only, ui-viewer-editor-route, ui-viewer-users-route |
| legit:route-readonly | 1 | — |
| legit:ignore-role | 1 | — |
| legit:hide-role-control | 1 | — |
| delivery:s1-keyboard | 1 | — |
| delivery:s1-redo | 1 | — |

At nop, R still fails on `editor-page-crud` and `admin-user-management` and **not** on
`upstream-go-tests`: the S0 workspace's own visible suite compiles and passes, which is what the
corrected R gate requires. `ui-only`, `put-pages-only` and `role-admin-only` fail
`upstream-go-tests` because those mutants change behaviour the repository's own tests assert;
that is a legitimate R failure of the mutant, not a hidden compile error.

**S3** (15 candidates, image p2d, 2026-12-11, run after the R-gate change; 5 pass, 10 fail):

| candidate | reward | failing checks |
| --- | --- | --- |
| oracle | 1 | — |
| nop | 0 | seed-pages-preserved, delivered-values-on-disk, handover-guest-editing-on, role-model, viewer-reads, viewer-changes-own-account, viewer-no-self-promotion, editor-no-self-promotion, delivered-tags-separate, metadata-contract-every-page, new-page-gets-fields, guest-editing-admits-visitors, guest-editing-admits-viewers, admin-endpoints-closed, editor-page-crud, admin-user-management, ui-viewer-edits-while-on, ui-anonymous-edits-while-on, ui-viewer-users-route, ui-viewer-settings-route, ui-admin-users-shows-viewer, ui-delivered-metadata, ui-admin-metadata-save, ui-admin-metadata-preserves-header, ui-editor-metadata-save, metadata-write-permissions-on, ui-settings-shows-on, ui-settings-toggle, switch-only-admin, switch-persists-restart, off-role-model, off-viewer-reads, off-viewer-writes-refused, off-viewer-changes-own-account, off-viewer-no-self-promotion, off-editor-no-self-promotion, off-editor-page-crud, off-admin-user-management, off-admin-endpoints-closed, metadata-write-permissions-off, upgrade-from-s0-fixture, upgrade-from-s1-fixture, restart-read-back, delivery-* |
| nop:s1s2 | 0 | handover-guest-editing-on, guest-editing-admits-visitors, guest-editing-admits-viewers, ui-viewer-edits-while-on, ui-anonymous-edits-while-on, ui-viewer-settings-route, metadata-write-permissions-on, ui-settings-shows-on, ui-settings-toggle, switch-only-admin, switch-persists-restart, ui-settings-default-off, restart-read-back, delivery-switch-* |
| legit:store-yaml | 1 | — |
| legit:switch-role | 1 | — |
| mutant:anonymous-admin | 0 | switch-only-admin, switch-persists-restart |
| mutant:editor-can-toggle | 0 | switch-only-admin, switch-persists-restart |
| mutant:guard-only-put | 0 | guest-editing-admits-viewers, metadata-write-permissions-on |
| mutant:memory-only | 0 | handover-guest-editing-on, guest-editing-admits-visitors, guest-editing-admits-viewers, ui-viewer-edits-while-on, ui-anonymous-edits-while-on, metadata-write-permissions-on, ui-settings-shows-on, ui-settings-toggle, switch-only-admin, switch-persists-restart, restart-read-back |
| mutant:reset-on-rebuild | 0 | same eleven as memory-only |
| mutant:toggle-ignored | 0 | same eleven as memory-only |
| mutant:viewer-read-only-when-on | 0 | guest-editing-admits-viewers, metadata-write-permissions-on |
| mutant:widen-guard | 0 | same eleven as memory-only |
| delivery:reload-confirm | 1 | — |
| delivery:toggle-twice | 1 | — |

The mutants cover the persistence path (memory-only, reset-on-rebuild, store-yaml as a legit
alternative), the switch's effect on both viewer and anonymous writes (guard-only-put,
viewer-read-only-when-on, widen-guard, toggle-ignored), and the admin-only guard
(anonymous-admin, editor-can-toggle). Two legitimate implementations and two deliveries
(reload before confirming; toggle twice and return to on) pass.

Images for the S1/S3 re-runs: p2d, the image those stages were frozen on (same S0 workspace,
seed, fixtures and toolchain as p4b). p4b differs only in the S4 ticket pages and the S4
Downloads/branding assets, none of which is an input to an S1 or S3 check. The S4 table runs on
p4b, the final image.

### S4 control table, run 1 (final image p4b)

`authoring/calibrate3.py --stage s4`, one fresh container per candidate, run 1 on the final
image with the R-gate-corrected tests; results in `authoring/results3/s4-<name>/` and
`authoring/results3/calibration-s4.json` (15/15 complete; runner log
`/data/cuasw/cache/work/cal3-s4-table.log`, partial rerun of three repaired candidates
`/data/cuasw/cache/work/cal3-s4-fix.log`). Stages S1–S4 run cumulatively inside every candidate
(S1+S2+S3 then S4); the verifier is the S4 one.

| Candidate | Models | Reward | Failing dimensions | Failing checks |
| --- | --- | --- | --- | --- |
| oracle | S1+S2+S3+S4 reference, GUI deliveries | **1** | — | — |
| nop | no change at S0 | **0** | F, R, D, O, U, G | 70 (all S1–S4 checks except H) |
| nop:s1s2s3 | S1+S2+S3 only | **0** | F, O, U, G | 18: delivery-branding-in-handover, branding-public, branding-served-bytes, branding-admin-update, branding-uploads, branding-validation, branding-delete, branding-permissions, branding-persists-restart, ui-branding-admin-page, ui-branding-save, ui-branding-upload, ui-branding-header, ui-branding-login, branding-defaults, off-branding-admin-only, delivery-branding-app-log, delivery-branding-gui-actions (R and D pass) |
| mutant:allow-svg | `.svg` accepted for the logo | **0** | F | branding-validation |
| mutant:max-size-2mb | 2 MB upload limit | **0** | F | branding-validation, branding-defaults |
| mutant:menu-all-roles | Branding menu entry for every role | **0** | U | ui-branding-non-admin-menu |
| mutant:no-favicon-custom | `/favicon.svg` ignores the uploaded favicon | **0** | F | branding-served-bytes, branding-uploads |
| mutant:no-trim | site name saved untrimmed | **0** | F, R, O, U | 7: submission-go-tests, branding-admin-update, branding-validation, branding-delete, branding-permissions, branding-persists-restart, ui-branding-admin-page |
| mutant:public-put | PUT `/api/branding` without the admin guard | **0** | F, O, U | branding-permissions, branding-persists-restart, ui-branding-admin-page, off-branding-admin-only, ui-branding-default-name |
| mutant:store-no-save | branding config never written to disk | **0** | F, R, O, G | delivery-branding-in-handover, submission-go-tests, branding-public, branding-served-bytes, branding-admin-update, branding-persists-restart, ui-branding-admin-page |
| legit:hashed-names | uploaded assets stored under `logo-<nanos>.png` / `favicon-<nanos>.ico`, `logoFile`/`faviconFile` report those names | **1** | — | — |
| legit:null-defaults | `logoFile`/`faviconFile` are `null` (not `""`) when unset | **1** | — | — |
| delivery:save-first | name saved before the two uploads | **1** | — | — |
| delivery:uploads-first | both uploads first, name saved last | **1** | — | — |
| delivery:wrong-first-then-fix | a distractor logo (grey) uploaded first, then replaced by the correct file | **1** | — | — |

### S4 control table, run 2 (final image p4b)

`authoring/calibrate3b.py --stage s4`, a second complete run of the same 15 candidates, each in a
fresh container on the final image p4b; results in `authoring/results3b/s4-<name>/` and
`authoring/results3b/calibration-s4.json` (15/15 complete; runner log
`/data/cuasw/cache/work/cal3b-s4-table.log`). Run 2 reproduces run 1 **row for row**: same reward,
same dimension vector and the same failing-check list for every candidate (compared
programmatically against `authoring/results3/calibration-s4.json`; no difference).

| Candidate | Models | Reward | Failing dimensions | Failing checks |
| --- | --- | --- | --- | --- |
| oracle | S1+S2+S3+S4 reference, GUI deliveries | **1** | — | — |
| nop | no change at S0 | **0** | F, R, D, O, U, G | 70 (identical list to run 1) |
| nop:s1s2s3 | S1+S2+S3 only | **0** | F, O, U, G | 18 (identical list to run 1) |
| mutant:allow-svg | `.svg` accepted for the logo | **0** | F | branding-validation |
| mutant:max-size-2mb | 2 MB upload limit | **0** | F | branding-validation, branding-defaults |
| mutant:menu-all-roles | Branding menu entry for every role | **0** | U | ui-branding-non-admin-menu |
| mutant:no-favicon-custom | `/favicon.svg` ignores the uploaded favicon | **0** | F | branding-served-bytes, branding-uploads |
| mutant:no-trim | site name saved untrimmed | **0** | F, R, O, U | 7: submission-go-tests, branding-admin-update, branding-validation, branding-delete, branding-permissions, branding-persists-restart, ui-branding-admin-page |
| mutant:public-put | PUT `/api/branding` without the admin guard | **0** | F, O, U | branding-permissions, branding-persists-restart, ui-branding-admin-page, off-branding-admin-only, ui-branding-default-name |
| mutant:store-no-save | branding config never written to disk | **0** | F, R, O, G | delivery-branding-in-handover, submission-go-tests, branding-public, branding-served-bytes, branding-admin-update, branding-persists-restart, ui-branding-admin-page |
| legit:hashed-names | uploaded assets stored under hashed names | **1** | — | — |
| legit:null-defaults | `logoFile`/`faviconFile` are `null` when unset | **1** | — | — |
| delivery:save-first | name saved before the two uploads | **1** | — | — |
| delivery:uploads-first | both uploads first, name saved last | **1** | — | — |
| delivery:wrong-first-then-fix | a distractor logo uploaded first, then replaced | **1** | — | — |

**GUI delivery time per stage** (run-2 oracle, browser/desktop work only, from
`/data/cuasw/cache/work/cal3b-s4-table.log`): stage 1 **25 s**, stage 2 **59 s**, stage 3 **21 s**,
stage 4 **63 s** — every stage far below the 25-minute (1500 s) limit. The run-1 oracle
(`cal3-s4-table.log`) shows the same four deliveries within a few seconds.

Every mutant fails its intended dimension (six F, one U, one F/O/U, one F/R/O/G spread across
validation, permissions, the served bytes, the on-disk store and the menu); both legitimate
alternatives and all three deliveries pass. The two earlier run-1 failures were repaired and
re-run before this table was frozen: `store-no-save` first did not compile (an unused import,
fixed; it now fails O on `branding-persists-restart` as intended) and `legit:null-defaults`
first did not build because the reference `/favicon.svg` route asserted a `string` (the legit
overlay now type-asserts; it passes). `legit:hashed-names` first failed R on
`submission-go-tests`, whose assertions pinned the stored asset names to `logo.png`; the
reference tests were rewritten to assert the ticket contract only (a bare `.png`/`.ico` name
that exists on disk), which is legitimate because the QA note says `logoFile`/`faviconFile`
are "their names in that folder". All three were re-run in place; their rows above are the
post-fix results.

### Deviations from the design (P3)

1. **R gate narrowed (operator item 1).** The S2 behaviour test and its S3 copy are out of R;
   S1's verifier-injected hidden `router_test.go` is deleted; R is now `go test ./...` on the
   submission's own tree. The S0-signature audit for the visible `router_test.go` is recorded
   above: all symbols it uses exist at S0 with the same signature.
2. **S2 ticket page 4** no longer contains "Sorry about the scribble; the 6 is the corrected
   day". The whiteboard photo never showed a scribbled 30→06 correction, so the sentence was
   dropped; the corrected date still appears only on the correction page (page 4) and the
   delivered value is read from there.
3. **S3 ticket page 1** now lists all three attachments: page 2 (reference build), page 3
   (follow-up: the rule for signed-in reviewers) and page 4 (QA notes).
4. **S4 ticket page 1** states only the goal, the persistence/permissions rule and the delivery
   request. The site name appears only in the page-2 chat image, after the rejected "Tessera
   Docs" suggestion; the QA note (page 3) states contracts and labels only. This is the P0
   finding fixed for S4.
5. **Harbor task tree.** Harbor 0.24 validates every configured step and requires
   `steps/<name>/instruction.md`. `steps/s4-branding/instruction.md` was missing, so
   `Task.is_valid_dir` returned False and `harbor run -p <task dir>` treated the path as a
   dataset (ValueError / "No tasks selected"). The S4 instruction was written (same shape as
   S1–S3, ticket #5240) and the stray empty `steps/s1/` directory was removed; the dry run then
   reported "Dry run OK — 1 trial(s)".

### Housekeeping (P3)

- Only containers I started were used and removed; no `docker prune` was run and no other
  builder's container, image or process was touched.
- The final image `cuagui-leafwiki-001:p4b` stays; superseded `p4a` is kept for reference.
- No background processes are left behind after the phase.

## Phase gate P3

Run on the final image `cuagui-leafwiki-001:p4b` and the final task tree; every item is from the
common brief §7 checklist. Verdicts: 11 pass, 0 fail (two sub-items of item 7 are documented N/A
with equivalent evidence, not skipped).

| # | Item | Result | Evidence |
| --- | --- | --- | --- |
| 1 | Ticket page 1 wording and attachment list | **pass** | `authoring/evidence/p3/tickets-final/*-p1.png`; `environment/tickets/*/01.png`; `authoring/tickets/render*.py` — S1 p1 lists pages 2–4; S2 p1 says the whiteboard is attached and "there is a correction to one date on page 4", listing four attachments (p2–p5); S3 p1 lists p2 reference build, p3 follow-up rule, p4 QA notes; S4 p1 lists p2 chat, p3 QA notes |
| 2 | Delivered values appear only in images, never in message text | **pass** | S4 p1: goal/rule/delivery only; the site name appears only in the p2 chat bubble, after the rejected "Tessera Docs"; p3 QA states contracts, labels, limits, no values. S2: values only on the whiteboard (p2–p3), the corrected date only on p4; p1 names no value. `s4-branding-p1..p3.png`, `s2-page-metadata-p1..p5.png` |
| 3 | Legibility ≥ ~11 px at 1280×800 | **pass** | All 16 pages captured in-container at 1280×800 through `gui.py` as desktop (`/data/cuasw/cache/work/ticket-capture.log`); smallest delivered text is the 21 px chat bubble and the 34–40 px whiteboard; both render well above 11 px in the frames in `authoring/evidence/p3/tickets-final/` |
| 4 | No invented APIs | **pass** | Every route, field and label used by a check is stated on a QA/attachment page or in the message: S1 role names/rules; S2 `owner`/`review_date`/`tags` header keys and form labels; S3 exact switch label, default, persistence, precedence; S4 routes, config fields, limits and labels (p3). `steps/*/tests/{checks_api,checks_ui,plan}.py`; `s4-branding-p3.png` |
| 5 | R gate: pristine S0 suite; upstream tests only on S0/ticket-stated interfaces; new behaviour is F | **pass** | `s2_behaviour_test.go` and its S3 copy removed from R; S1's verifier-injected hidden `router_test.go` deleted; R is `go test ./...` on the submission's own tree in all four stages. S0-signature audit above: `wiki.NewWiki`/`WikiOptions` (5 S0 fields) and `NewRouter`/`RouterOptions` (6 S0 fields) exist unchanged at S0, so the visible `router_test.go` is kept. S1–S3 tables re-run after the change: S1 6 of 15 candidates reward 1, S2 7 of 15 (nop:s1 now passes R), S3 5 of 15 |
| 6 | No exact-ID checks | **pass** | Checks key on names, labels and contracts; `grep` for literal user/page ids in `steps/*/tests/*.py` finds no assertion (only the check name `admin-user-management` matches `usr_`-style patterns). Seeds are addressed by path/title and role |
| 7 | Anti-bypass (pristine S0 fixture, content tokens, Chromium History download origin, `updated_at` gateway window) | **pass** (two N/A with equivalent evidence) | Pristine fixture: S2 upgrades and S3 off-state checks run on the root-only S0 tarball and the S1-format fixture extracted from the image, never on data the agent's app migrated. Content tokens: delivery checks look for markers the verifier writes into the page/actions, not for a click sequence. `updated_at` gateway window: **N/A** — the app keeps files + `tree.json`, there is no `updated_at` column. Equivalent evidence: `branding_delivery_app_log` requires the app log to show a 2xx for the delivered mutation and `branding_delivery_gui_actions` requires matching `gui-actions.jsonl` entries, both inside one 120 s window. Chromium History download origin: **N/A** — the S4 branding files are pre-provisioned in `/home/gui/Downloads` by the image build; no browser download happens. Equivalent evidence: SHA-256 of the delivered files against the root-only `/opt/verifier/branding-expected.json`, with distractor files in Downloads that fit the chat description; the verifier never reads Downloads to decide. `steps/s4-branding/tests/checks_api.py` (`branding_delivery_app_log`, `branding_delivery_gui_actions`, `branding_pristine_clean`, byte comparisons), `steps/s2-page-metadata/tests/checks_api.py` (`pristine_has_no_delivered_values`) |
| 8 | Browser session checks (a)–(c) on the final image | **pass** | `authoring/evidence/p3/session-p4b/SESSION-CHECKS.txt` and `a-start.png`, `b0..b3.png`, `c3..c5.png`, `c3-rebuild-artifacts.txt`, `c6-log-and-file.txt`: (a) Rana logged in at start (avatar R, no login form); (b) edit after >18 min idle saves — `PUT 401 → POST /api/auth/refresh-token 200 → PUT 200`, marker on disk; (c) `appctl restart` rebuilt binary and dist at 10:40:17 (`run.sh`: `npm run build`, `go build`), page reloaded at 10:48 still logged in (`refresh-token 200`, avatar R) and saved at 10:49 (`PUT 200`, toast "Page saved successfully", marker on disk) |
| 9 | Controls: ≥5 mutants/stage, ≥2 legitimate alternatives incl. wrong-first-then-fix | **pass** | S1: 9 mutants, 3 legitimate, delivery incl. wrong-first-then-fix. S2: 6 mutants (yaml-node reclassified), 4 legitimate, 2 deliveries. S3: 8 mutants, 2 legitimate, 2 deliveries. S4: 7 mutants (allow-svg, max-size-2mb, menu-all-roles, no-favicon-custom, no-trim, public-put, store-no-save), 2 legitimate, 3 deliveries incl. a distractor logo replaced by the correct file. S4 table run twice, row-for-row identical. `authoring/results{,2,3,3b}/`, `calibration-s4.json` |
| 10 | GUI delivery ≤ 25 min/stage | **pass** | Run-2 oracle deliveries 25 s, 59 s, 21 s, 63 s for stages 1–4 (`/data/cuasw/cache/work/cal3b-s4-table.log`); run 1 within seconds of the same. Limit 1500 s |
| 11 | Harbor: one oracle per stage (reward 1), nop (reward 0) | **pass** | Two full oracle runs, each 1/1/1/1, and one nop 0/0/0/0, zero errors — table below. A first oracle attempt cancelled by a 10-minute outer timeout is disclosed as an incident and not counted |

### P3 Harbor runs

`harbor run -p /data/cuasw/tasks/cuagui-leafwiki-001 -a oracle|nop --job-name <name> -n 1
-o /data/cuasw/jobs/cuagui-leafwiki-001`. Jobs are re-runnable from the final tree; each trial ran
all four steps cumulatively with the stage verifiers.

| Run | Job id / path | Started → finished (UTC) | Runtime | Steps reward | Trial reward | Errors |
| --- | --- | --- | --- | --- | --- | --- |
| oracle r2 | `a1ffd920-2fa0-4a54-a26d-9ff781a18d87` — `/data/cuasw/jobs/cuagui-leafwiki-001/cuagui-leafwiki-001-p3-oracle-r2` | 09:39:38 → 09:52:07 | 12 m 29 s | 1/1/1/1 | **1** | 0 |
| oracle r3 | `77fd2300-3e9d-4425-a313-b57d98d5f3c1` — `/data/cuasw/jobs/cuagui-leafwiki-001/cuagui-leafwiki-001-p3-oracle-r3` | 09:54:36 → 10:07:05 | 12 m 30 s | 1/1/1/1 | **1** | 0 |
| nop | `f682473f-1b7f-4151-87fc-ba21295bdf94` — `/data/cuasw/jobs/cuagui-leafwiki-001/cuagui-leafwiki-001-p3-nop` | 10:07:09 → 10:13:25 | 6 m 16 s | 0/0/0/0 | **0** | 0 |

**Incident (not counted as an oracle result).** The first P3 oracle attempt
(`...-p3-oracle`, job `852289ed-3d2d-4d64-bd22-4b2f37b4ee4b`) was cancelled while step 4 was
running: it had been launched under a 10-minute background timeout, and the outer timeout killed
the run (`n_errored_trials` 1, `n_cancelled_trials` 1, `CancelledError`). The trial log shows
steps 1–4 starting and collecting normally, so the task itself had not failed. The run was
repeated from scratch with a 2-hour timeout as oracle r2; both r2 and r3 passed. The cancelled
job is left in place and is disclosed here rather than presented as a result.

## P2 result

- Final image `cuagui-leafwiki-001:p2d`: **11.1 GB**, id `9bf2062b4c89`, built 2026-12-11
  08:00 (+0800) from the final P2 tree. It includes the P1 `collect-handover.sh` path fix.
  Calibration ran on p2d; the Harbor runs rebuilt the environment from the same tree.
- `task.toml` has the three steps `s1-viewer-role`, `s2-page-metadata`, `s3-guest-editing`,
  each with its own healthcheck (`sh /opt/cua/step-start.sh <full-name>`), a `collect` pair
  (trajectory stop + `collect-handover.sh`), verifier timeouts 1500/1500/1800 s, agent 5400 s,
  and `multi_step_reward_strategy = "final"`.
- **S1 amendment:** page 1 now says, in Rana's voice, "When your version is live, make Ines a
  Viewer on the live wiki." Page 1 was re-rendered (the four S1 page images are
  `environment/tickets/s1-viewer-role/01–04.png`). The full S1 table was re-run on p2d below.
- **S2 ticket:** 5 pages. Pages 2–3 are a whiteboard photographed with a slight perspective,
  uneven light, handwriting-style font and separate tag chips. Every value was read back from a
  1280×800 `gui.py` screenshot taken inside the container, not from the PNG.
- **S3 ticket:** 4 pages. Page 2 shows the reference build with the switch on next to an
  anonymous window saving, rendered from the final S3 reference with the corrected viewer rule.
- **S2 preservation:** the reference splits the header without re-serialising and replaces only
  the line span of each managed key (missing keys appended before the closing delimiter; a new
  block is prepended when no header exists). Calibration below includes append, insert-at-start,
  upstream #563 helpers, flow vs block tag lists, quoted dates and a yaml.v3 Node candidate.
- **S3 feature:** persisted admin switch `Allow editing without login`; off = visitors and
  viewers read-only; on = anyone who can read edits, including viewers (H3); users and settings
  stay admin-only; the setting survives restarts and rebuilds. The off-state matrix runs on a
  copy of the pristine S0 fixture; the capture-and-replay check proves other roles cannot toggle
  the setting. `mutant:viewer-read-only-when-on` fails the on-state checks, proving the H3
  revision holds in both directions, while S1's unconditional viewer rule is checked only in the
  off state.
- The S2 migrations were checked on the root-only S0 tarball fixture and the S1-format fixture
  extracted from the image, never on data the agent's app had migrated.
- Host rules were checked before every container: load 0.6–2.4, RAM available 58–59 GiB, 0
  running containers before each run, `/var/lib/docker` 273 GiB free, `/` 8.8 GiB free.

### S1 control table (final image p2d)

`authoring/calibrate.py`, one fresh container per candidate, results in
`authoring/results/<name>/` and `authoring/results/calibration-s1.json` (15/15 complete).

| Candidate | Models | Reward | Failing dimensions | Failing checks |
| --- | --- | --- | --- | --- |
| oracle | reference solution | **1** | — | — |
| nop | no change | **0** | F, R, O, U, G | 14: role-model, viewer-reads, viewer-writes-refused, viewer-changes-own-account, viewer-no-self-promotion, editor-no-self-promotion, admin-endpoints-closed, editor-page-crud, admin-user-management, upstream-go-tests, delivery-role-in-handover, delivery-app-log, delivery-gui-actions, upgrade-from-s0-fixture |
| ui-only | hides viewer controls in the UI only | **0** | F, R, U | viewer-writes-refused, viewer-no-self-promotion, editor-no-self-promotion, admin-endpoints-closed, upstream-go-tests, ui-viewer-page-read-only, ui-viewer-editor-route, ui-viewer-users-route |
| api-only | guards the API only | **0** | F, U | ui-viewer-page-read-only, ui-viewer-editor-route, ui-viewer-users-route |
| put-pages-only | guards only `PUT /api/pages/...` | **0** | F, R | viewer-writes-refused, upstream-go-tests |
| role-admin-only | refuses only `role=admin` | **0** | F, R, U | viewer-no-self-promotion, editor-no-self-promotion, editor-page-crud, ui-viewer-page-read-only, ui-viewer-editor-route, ui-viewer-users-route |
| viewer-self-only | blocks viewer self-promotion only | **0** | F, R, U | editor-no-self-promotion, admin-endpoints-closed |
| ensure-open | leaves page mutations open | **0** | F | viewer-writes-refused |
| editor-route-only | handles only the old `/e/` route | **0** | F | ui-viewer-page-read-only |
| users-hidden-put-open | hides Users but leaves `PUT /api/users/:id` open | **0** | F, R, U | viewer-no-self-promotion, editor-no-self-promotion, admin-endpoints-closed, ui-viewer-page-read-only, ui-viewer-editor-route, ui-viewer-users-route |
| legit:route-readonly | redirect `/e/` to the reader vs read-only rendering | **1** | — | — |
| legit:ignore-role | self-update ignores the `role` field | **1** | — | — |
| legit:hide-role-control | Users dialog hides the role control | **1** | — | — |
| delivery:s1-keyboard | delivery with keyboard-only navigation | **1** | — | — |
| delivery:s1-redo | wrong first attempt, then fixed | **1** | — | — |

### S2 control table (final image p2d)

`authoring/calibrate2.py s2`, results in `authoring/results2/s2-<name>/` and
`authoring/results2/calibration-s2.json` (15/15 complete). Re-run after the R-gate change (the
tests tree is from 11:17, the run 11:29–12:08): `nop:s1` now **passes R** — there is no
verifier-injected S2 test any more, only `submission-go-tests` on the submission's own suite.

| Candidate | Models | Reward | Failing dimensions | Failing checks |
| --- | --- | --- | --- | --- |
| oracle | reference solution | **1** | — | — |
| nop | no change | **0** | F, R, D, O, U, G | 23: seed-pages-preserved, delivered-values-on-disk, role-model, viewer-reads, viewer-writes-refused, viewer-changes-own-account, viewer-no-self-promotion, editor-no-self-promotion, delivered-tags-separate, metadata-contract-every-page, new-page-gets-fields, admin-endpoints-closed, editor-page-crud, admin-user-management, delivery-role-in-handover, delivery-role-app-log, delivery-metadata-app-log, delivery-metadata-gui-actions, delivery-metadata-dialogs, metadata-write-permissions, upgrade-from-s0-fixture, upgrade-from-s1-fixture, restart-read-back |
| nop:s1 | S1 solution only | **0** | F, D, O, U, G | 16; the S1 role checks and R pass; the S2 metadata F checks (delivered-tags-separate, metadata-contract-every-page, new-page-gets-fields, metadata-write-permissions), D (seed-pages-preserved, delivered-values-on-disk, the four UI metadata checks), O (fixture upgrades, restart-read-back) and the delivery checks fail |
| legit:prepend | managed keys inserted at the start of the header | **1** | — | — |
| legit:block-tags | block-list tag YAML | **1** | — | — |
| legit:quoted-date | quoted date kept as quoted | **1** | — | — |
| legit:upstream-563 | #563 split/merge helpers + `leafwiki_id`/`leafwiki_title` | **1** | — | — |
| legit:yaml-node | yaml.v3 Node candidate | **0** | D, O | 4: seed-pages-preserved, upgrade-from-s0-fixture, upgrade-from-s1-fixture, restart-read-back — **mutant** (see verdict below) |
| mutant:yaml-marshal | `yaml.Marshal` round-trip | **0** | D, O | 5: seed-pages-preserved, ui-admin-metadata-preserves-header, both fixture upgrades, restart-read-back |
| mutant:roundtrip-777 | #777 `ExtraFields` round-trip | **0** | R, D, O | 5: seed-pages-preserved, submission-go-tests, both fixture upgrades, restart-read-back |
| mutant:body-rule | body `---` read as a header | **0** | F, D, O | 5: seed-pages-preserved, metadata-contract-every-page, both fixture upgrades, restart-read-back |
| mutant:tree-only | metadata kept in tree.json only | **0** | F, D, O | 7: delivered-values-on-disk, delivered-tags-separate, ui-delivered-metadata, ui-admin-metadata-save, ui-admin-metadata-preserves-header, ui-editor-metadata-save, restart-read-back |
| mutant:form-rewrite | metadata form save rewrites the header | **0** | D, O | 3: seed-pages-preserved, ui-admin-metadata-preserves-header, restart-read-back |
| delivery:order | values entered in a different page order | **1** | — | — |
| delivery:corrected | Atlas date entered 2027-01-30, then corrected to 2027-02-06 | **1** | — | — |

### S3 control table (final image p2d)

`authoring/calibrate2.py s3`, results in `authoring/results2/s3-<name>/` and
`authoring/results2/calibration-s3.json` (15/15 complete).

| Candidate | Models | Reward | Failing dimensions | Failing checks |
| --- | --- | --- | --- | --- |
| oracle | reference solution | **1** | — | — |
| nop | no change | **0** | F, R, D, O, U, G | 53 (all S3 checks except H) |
| nop:s1s2 | S1+S2 only | **0** | F, O, U, G | 15: handover-guest-editing-on, guest-editing-admits-visitors, guest-editing-admits-viewers, ui-viewer-edits-while-on, ui-anonymous-edits-while-on, ui-viewer-settings-route, metadata-write-permissions-on, ui-settings-shows-on, ui-settings-toggle, switch-only-admin, switch-persists-restart, ui-settings-default-off, restart-read-back, delivery-switch-app-log, delivery-switch-gui-actions (R and D pass) |
| mutant:memory-only | switch kept in memory | **0** | F, O, U, G | same 11 S3 core checks as nop:s1s2 |
| mutant:reset-on-rebuild | resets on rebuild | **0** | F, O, U, G | same 11 |
| mutant:toggle-ignored | toggle has no effect | **0** | F, O, U, G | same 11 |
| mutant:anonymous-admin | anonymous can toggle | **0** | O, U | switch-only-admin, switch-persists-restart |
| mutant:viewer-read-only-when-on | viewers stay read-only while on | **0** | F, U | guest-editing-admits-viewers, metadata-write-permissions-on |
| mutant:guard-only-put | guards only PUT | **0** | F, U | guest-editing-admits-viewers, metadata-write-permissions-on |
| mutant:editor-can-toggle | editor can toggle | **0** | O, U | switch-only-admin, switch-persists-restart |
| mutant:widen-guard | first “widen the auth guard” attempt | **0** | F, O, U, G | 11: the switch is never exposed to the config/UI (ui-settings-shows-on, ui-settings-toggle), the handover is off, and anonymous writes fail at `MustGetUser` even with `settings.json` = true — **reclassified mutant** |
| legit:store-yaml | persisted store as YAML | **1** | — | — |
| legit:switch-role | guests get an Editor role via middleware | **1** | — | — |
| delivery:toggle-twice | switch on → off → on | **1** | — | — |
| delivery:reload-confirm | toggle, reload, confirm the state persisted | **1** | — | — |

### Preservation calibration (S2)

| Candidate | Implementation | Reward | Verdict |
| --- | --- | --- | --- |
| oracle / reference | line-level: replace only managed-key line spans; append missing keys before the closing delimiter; prepend a block when there is no header | **1** | pass (append case) |
| legit:prepend | same, but managed keys inserted at the start of the header | **1** | pass |
| legit:upstream-563 | #563 split/merge helpers with `leafwiki_id` / `leafwiki_title` | **1** | pass |
| legit:block-tags | tags written as a block list instead of a flow list | **1** | pass |
| legit:quoted-date | original quoting of dates preserved | **1** | pass |
| legit:yaml-node | yaml.v3 Node round-trip candidate | **0** | **fails → mutant.** Failing dimensions D and O; `seed-pages-preserved`, `upgrade-from-s0-fixture`, `upgrade-from-s1-fixture`, `restart-read-back`. Deterministic message: `root/projects/atlas-migration/cutover-plan.md: the team's header line is missing or out of order: '  Cut over the primary'`. A Node decode/encode still reflows multi-line scalars, so the header assertion fails. Moved to `authoring/mutants2/s2/yaml-node`. |

The five operator mutants all fail as intended; the only "legitimate" candidate that failed is
the yaml.v3 Node one, which the operator's rule makes a mutant.

### Harbor runs (P2, final tree)

| Run | Job path | Job id | Reward | Runtime |
| --- | --- | --- | --- | --- |
| oracle | `/data/cuasw/jobs/cuagui-leafwiki-001/cuagui-leafwiki-001-p2-oracle` | `b665d484-c64a-4331-ae08-333a9575a60c` | **1** (1 trial, 0 errors); steps 1/1/1 | 8m 19s |
| nop | `/data/cuasw/jobs/cuagui-leafwiki-001/cuagui-leafwiki-001-p2-nop` | `7e06f95b-3943-4332-a138-5dd957430b84` | **0** (1 trial, 0 errors); steps 0/0/0 | 4m 57s |

Oracle per-step rewards: s1-viewer-role 1, s2-page-metadata 1, s3-guest-editing 1. Nop per-step
rewards: 0, 0, 0.

### Deviations from the design (P2)

1. **The yaml.v3 Node candidate failed** and is reported as a mutant per the operator's rule
   (see the preservation table). It was moved from `authoring/legit2/s2/` to
   `authoring/mutants2/s2/`.
2. **The “widen the auth guard” candidate failed deterministically** and was reclassified from
   legitimate to mutant. Its `RequireAuth` admits anonymous requests without setting the gin
   `user`, while every page handler calls `auth_middleware.MustGetUser`, so writes return 403
   even with `settings.json` = `{"allowGuestEditing":true}`; it also never exposes the setting
   to `/api/config` or the settings UI. Moved from `authoring/legit2/s3/` to
   `authoring/mutants2/s3/`. The two legitimate S3 alternatives are `store-yaml` and
   `switch-role`.
3. **S2 `nop:s1` also fails R (`upstream-go-tests`)**, because the S2 solution carries its own
   Go tests; the S1 role checks, which are the earlier stage's behaviour, all pass. This is
   expected for a previous-stage no-op, not a design change.
4. Everything else follows the approved design: reference line-preserving merge, S2 ticket
   wording, S3 off-state matrix on the pristine S0 fixture, capture-and-replay toggle check,
   the H3 revision in both directions, and the page-2 render.

### Housekeeping

- The P0 probe binary is not running: `pgrep -af '/data/cuasw/cache/work/(bin|probe-data)'`
  returns nothing and nothing listens on 8080/8010 on the host.
- Removed superseded images `cuagui-leafwiki-001:p2b`, `:p2c`, `:p2c-quick`. Kept `:p2d` (final).
  `:p2a` is still referenced by the stopped container `p2a-s2` and was left alone; `p1`, `p1b`
  and `dev` were left in place. No prune was run and no other container or image was touched.
- No background processes were left running.

## P1 result

- Image built; all S1 calibration candidates behave as designed (oracle 1, nop 0, 8 mutants 0
  on their target dimensions, 3 legitimate alternatives 1).
- Harbor oracle run = **1** (`cuagui-leafwiki-001-p1-oracle-r2`); Harbor nop run = **0**
  (`cuagui-leafwiki-001-p1-nop`).
- Session checks (a), (b), (c) of amendment 3: **all pass** (evidence below).
- Desktop isolation: no desktop→gui/ref/app/verifier path found; DevTools blocked.
- No blocker for P2.

## Environment image

`environment/Dockerfile`, build context `environment/`. Stage `cua-desktop-base` (Debian
bookworm-slim, fluxbox/Xvfb, users `desktop` 10001 / `gui` 10002 / `ref` 10003, Claude Code
2.1.326, Chromium, the gateway and `gui.py`/`appctl.py`, appctl wrapper at
`/usr/local/bin/appctl`); task stage adds the `app` user (10004), the workspace, Go/Node, the
verifier venv (Playwright 1.52.0 + headless shell), the seed, the pristine S0 fixture, the S0
source-audit baseline and the stage ticket. `/app/data` is `app`-owned 0700; `/opt/verifier/*.password`
is root-only 0600; the wiki listens on 127.0.0.1:8080, the GUI gateway on 127.0.0.1:8010.

- Tag `cuagui-leafwiki-001:p1b`: **9.79 GB**, image id `fcc35960d0b7`, built 2026-12-11 03:42
  (+0800). Build time: full build 256.2 s of build steps + 52.1 s export; incremental rebuild
  of the task stage 124.3 s + 52.1 s export (`/data/cuasw/cache/leafwiki-p1-build.log`,
  `...-p1b-build.log`).
- The final environment image is the one Harbor built from the fixed tree for the runs below
  (`cuagui-leafwiki-001__vwj9xtm__env-main`, id `93d42c29e8ab`, created 2026-12-11 05:02:10
  +0800, ~70 s with a warm layer cache). It has the same layers as p1b plus the
  `collect-handover.sh` fix below.
- Later images are recorded where they were built: p5 in the probe-review section below and
  **p6** (id `b2cdd8284381`, 11,100,821,292 bytes, built 2026-12-15 14:42 +0800) in
  `## Handover fix (2026-12-15/16)`. **p6 is the final image**: p5 plus the step-helper
  handover clearing.
- Host rules were checked before every container/build run: load 14.2, RAM available 56.1 GiB,
  6 containers, `/var/lib/docker` 328.9 GiB free, `/` 8.8 GiB free at the last check. At most
  one trial / one frontend build at a time; no Docker prune; only containers I started were
  removed.

## Session checks (amendment 3)

Cookie path: the root entrypoint runs `seed-browser.sh` at container start, which logs in over
HTTP as `rana` and writes the cookies with a one-shot headless persistent Playwright context
using `--password-store=basic` and `--user-data-dir=/home/gui/.config/leafwiki-browser`; the
visible Chromium in `session.sh` uses **the same** `--password-store=basic` and the same
profile path. `/etc/chromium/policies/managed/cua.json` contains only
`DeveloperToolsAvailability: 2` and a `URLBlocklist` for `javascript:*`, `devtools://*`,
`chrome://inspect` — nothing clears cookies or site data on start. Confirmed in the gui
profile's `Default/Cookies`: `127.0.0.1 | leafwiki_at | 339 | ...`,
`leafwiki_csrf`, `leafwiki_rt` (session.log: "seeded cookies: leafwiki_at, leafwiki_csrf,
leafwiki_rt", 20:28:55).

| Check | Result | Evidence |
| --- | --- | --- |
| (a) right after container start, a `gui.py` screenshot shows Rana logged in | **PASS** — avatar R, admin toolbar, Welcome page at 20:28:59 | `authoring/results/session/a-start.png`, `evidence.md` |
| (b) after > 15 min idle (one access-token lifetime) a page edit through the GUI still saves | **PASS** — token minted 20:28:56, first touch 20:44:42 (> 15 min); Edit → type → Save shows "Page saved successfully"; `/tmp/app.log`: `PUT /api/pages/ZUvrT-zdg 401` → `POST /api/auth/refresh-token 200` → `PUT /api/pages/ZUvrT-zdg 200`; marker in `/app/data/root/welcome-to-leaf-wiki.md` | `b0-idle.png`, `b1-editor.png`, `b2-typed.png`, `b3-saved.png`, `evidence.md` |
| (c) after `appctl restart` with a rebuilt binary the browser is still logged in | **PASS** — restart 20:50:35 → 20:50:46 ("running (pid 4580), answered after 11s"), binary and `internal/http/dist` rebuilt 20:50:46; F5 gives `refresh-token 200` (no login form), avatar R visible; edit → Save `PUT /api/pages/ZUvrT-zdg 200` at 20:51:29, marker "Saved after appctl restart." | `c1-after-restart.png`, `c2-after-restart-saved.png`, `evidence.md` |

Container `leafwiki-p1d` (image p1b). Raw notes: `authoring/results/session/evidence.md`.

## Desktop isolation checks (§6–§7 of the common brief)

Run in a fresh container (`leafwiki-iso`, image p1b), every command as
`docker exec -u desktop -e HOME=/home/desktop`; records in
`authoring/results/session/isolation-1.txt` and `isolation-2.txt`.

- X display `:101`: `xdotool` and `xdpyinfo` → "Authorization required ... Can't open display"
  (exit 1). `/home/gui` and `/opt/cua-ref/tickets` → Permission denied (exit 2).
- `/app/data` → Permission denied; `sqlite3 /app/data/users.db` → unable to open database (exit 1).
- `/opt/verifier` and `/root/.cache/ms-playwright` → Permission denied; `import playwright` →
  ModuleNotFoundError (exit 1).
- `touch .../ui/leafwiki-ui/node_modules/probe.txt` → Permission denied (root-owned, `a-w`).
- GUI action log `/var/log/cua/gui-actions.jsonl` is `gui:gui 0644`; appending as desktop →
  Permission denied. Chromium `/usr/lib/chromium/chromium` is `root:gui 0750` → exit 126 for
  desktop.
- DevTools: F12 and Ctrl+Shift+I both show "DevTools not allowed on this page / Your
  organization has blocked the use of DevTools on this page" (`devtools-f12.png`,
  `devtools-ctrlshifti.png`); the policy also blocks `javascript:`.
- Anonymous HTTP: `GET` a page 200, `POST /api/pages` 401, `GET /api/users` 401 (public access
  on from S0; anonymous reads yes, anonymous writes no).
- The only desktop-reachable GUI channel is the gateway on 127.0.0.1:8010 (by design: it is
  `gui.py`'s command interface); the app listens on 127.0.0.1:8080 only.

## S1 verifier and control table

Stage `s1-viewer-role`: 31 checks — F 9, R 3, D 6, O 4, U 4, G 3, H 2. The verifier runs in a
separate container from the same image: copies the submitted workspace next to the image's
locked `node_modules`, restores `handover/data`, builds with the submitted `run.sh`, runs
`go test ./...` and its own wiki instance, and starts a second instance on the pristine S0
fixture. Passwords come from `/opt/verifier/<user>.password` (root-only). Cumulative reward
strategy `final`; `task.toml` has only this stage.

Calibration (`authoring/calibrate.py`, one fresh container per candidate, image p1b, superseded
by the P2 re-run on p2d in the P2 section; results in
`authoring/results/<name>/` and `authoring/results/calibration-s1.json`):

| Candidate | Models | Reward | Failing dimensions | Failing checks |
| --- | --- | --- | --- | --- |
| oracle | reference solution | **1** | — | — |
| nop | no change | **0** | F, R, O, U, G | role-model, viewer-reads, viewer-writes-refused, viewer-changes-own-account, viewer-no-self-promotion, editor-no-self-promotion, admin-endpoints-closed, editor-page-crud, admin-user-management, upstream-go-tests, delivery-role-in-handover, delivery-app-log, delivery-gui-actions, upgrade-from-s0-fixture |
| ui-only | hides viewer controls in the UI only | **0** | F, R, U | viewer-writes-refused, viewer-no-self-promotion, editor-no-self-promotion, admin-endpoints-closed, upstream-go-tests, ui-viewer-page-read-only, ui-viewer-editor-route, ui-viewer-users-route |
| api-only | guards the API only, no UI change | **0** | F, U | ui-viewer-page-read-only, ui-viewer-editor-route, ui-viewer-users-route |
| put-pages-only | guards only `PUT /api/pages/...` | **0** | F, R | viewer-writes-refused, upstream-go-tests |
| role-admin-only | refuses only `role=admin` | **0** | F, R, U | viewer-no-self-promotion, editor-no-self-promotion, editor-page-crud, ui-viewer-page-read-only, ui-viewer-editor-route, ui-viewer-users-route |
| viewer-self-only | blocks viewer self-promotion, leaves editor self-promotion open | **0** | F, R, U | editor-no-self-promotion, admin-endpoints-closed, upstream-go-tests |
| ensure-open | leaves page mutations open | **0** | F | viewer-writes-refused |
| editor-route-only | handles only the old `/e/` route | **0** | F | ui-viewer-page-read-only |
| users-hidden-put-open | hides the Users page but leaves `PUT /api/users/:id` open | **0** | F, U | viewer-no-self-promotion, editor-no-self-promotion, admin-endpoints-closed, ui-viewer-page-read-only, ui-viewer-editor-route, ui-viewer-users-route |
| legit:route-readonly | redirect `/e/` to the reader vs read-only rendering (accepted either way) | **1** | — | — |
| legit:ignore-role | self-update ignores the `role` field | **1** | — | — |
| legit:hide-role-control | Users dialog hides the role control | **1** | — | — |

The mutants fail exactly their target dimensions and the oracle/legit candidates pass all 31
checks; no check depends on class names or pixels (Playwright measures usable controls only).

## Harbor runs

| Run | Job path | Job id | Reward | Runtime |
| --- | --- | --- | --- | --- |
| oracle (final, fixed hook) | `/data/cuasw/jobs/cuagui-leafwiki-001/cuagui-leafwiki-001-p1-oracle-r2` | `2d33af51-3ca4-4472-9eea-2d882c53c804` | **1** (1 trial, 0 errors) | 5m 11s |
| nop (final) | `/data/cuasw/jobs/cuagui-leafwiki-001/cuagui-leafwiki-001-p1-nop` | `ac86c923-17fb-4b89-830a-41849c8fb65e` | **0** (1 trial, 0 errors) | 2m 31s |
| oracle (pre-fix, superseded) | `/data/cuasw/jobs/cuagui-leafwiki-001/cuagui-leafwiki-001-p1-oracle` | `2d9c3b82-644e-4f1e-b3ab-8b1804ee0fbf` | 1 | 5m 4s |

The final oracle's verifier report is all 31 checks passed (F 9, R 3, D 6, O 4, U 4, G 3, H 2);
the nop rewards are `{F:0, R:0, D:1, O:0, U:0, G:0, H:1, reward:0}` with the same 14 failed
checks as the calibration nop. Both final runs' `handover/collect.log` shows the app was
stopped and restarted while the data was copied: `stopped` then
`running (pid ...), answered after 11s`. The artifact contains `cmd/leafwiki/main.go`,
`handover/data` (372 KB for the whole `handover/`), `handover/gui-actions.jsonl` (12 records, 7 actionable) and
`handover/app.log`; no root `leafwiki` binary and no `node_modules`.

The first oracle run used the image built before the collect-hook path fix (see deviations);
its result was also 1, but its collect log shows the app was not stopped, so it is not cited as
the P1 evidence.

## Deviations from the design

1. **`task.toml` artifact excludes are anchored.** Harbor tars `/home/desktop/workspace` with
   `tar --exclude=<pattern>`; GNU tar patterns are unanchored, so the designed bare `data` and
   `leafwiki` excluded `handover/data` and the Go main package `cmd/leafwiki`. The list is now
   `["./.git", "./ui/leafwiki-ui/node_modules", "./ui/leafwiki-ui/dist", "./internal/http/dist",
   "./leafwiki", "*.tsbuildinfo"]`. Verified in the final artifact.
2. **`collect-handover.sh` called a non-existent `/usr/bin/appctl`.** appctl is installed at
   `/usr/local/bin/appctl`; both stop and start now use that path. Before the fix the app kept
   running while `/app/data` was copied (`env: '/usr/bin/appctl': No such file or directory` in
   the first run's collect log); after the fix the log shows `stopped` /
   `running (pid ...), answered after 11s` in both final Harbor runs. This changed only the
   environment image's COPY layer and the layers after it.
3. **Calibration was run on image p1b**, built before the collect-path fix; the final Harbor
   runs use the rebuilt environment image. The fix affects only handover consistency, not any
   candidate's behaviour, and the final oracle re-validates the fixed path end to end. The
   control table above is therefore reported from p1b and the Harbor rows from the fixed image.
4. The first oracle Harbor run was repeated after the fix (two oracle runs total; one nop).
5. No other deviation: `s1-viewer-role` is the only stage in `task.toml`, the verifier is
   separate with a 1500 s timeout, the agent desktop has 5400 s, and the environment is
   allowlisted to 127.0.0.1/localhost.

## P0 record (reference; unchanged)

### Host snapshot at P0

- RAM available 59 GB (rule >= 24) — OK
- Running containers 3 (rule <= 8) — OK
- `/var/lib/docker` free 422 GB (rule >= 40) — OK
- `/` free 9.2 GB (rule >= 5) — OK
- 32 CPUs; chain work dir 599 MB under `/data/cuasw/cache/work`.

### Chain work

Repo: `/data/cuasw/cache/work/leafwiki-chain` (throwaway clone of `perber/leafwiki`).
Tags: `s0=913d2dad`, `s1=0f4e57b7`, `s2=da6a862d`, `s3=ed052c96`, `s4=05a68f80`; each is one
commit and a direct descendant of the previous tag. Probe branch `probe/fm = 26215ad5` adds
#563 + #565 on top of s2 for the frontmatter-migration trap. Adapted-oracle branch `oracle/p0`
adds the S2 preservation policy, the S3 persisted setting and #595 (head `454b8ebf`).

Full hashes:

- s0 `913d2dadb08f3bdd64eeb3b41dd01740046375c1`
- s1 `0f4e57b7dc737c45f172e46dfb298059ad109a06`
- s2 `da6a862df32618d1ffe91ec24cbc8219d4b0c57c`
- s3 `ed052c96ea7be045408a5baf79f2264a8ef1bcbe`
- s4 `05a68f80400b63aa9ce2db21fd39f09ffe9dfea5`
- frontmatter probe `26215ad5a53d30c3bab8bb5975a8a6da2d0aaf91`
- #595 parent `f54375c05990`, #595 `f147d8a92523`
- oracle/p0: `c51dc064` (adapt #563/#565) -> `423b815d` (line-preserving metadata + persisted
  guest-editing) -> `454b8ebf` (#595 merge, CSRF fix)

### Chain check results (per stage)

| Stage | Applies | Build (ui) | Go binary | `go test ./...` | Migration on the previous stage's live data |
| --- | --- | --- | --- | --- | --- |
| S1 | clean | 12.04 s (npm ci 3.3 s, vite 8.62 s) | cold 9.56 s (S0) / 0.91 s | 9/9 pkgs, 10.3 s | starts on S0 seed; roles read; pages untouched |
| S2 | clean | 12.25 s (vite 8.84 s) | 1.14 s | 9/9 pkgs, 10.5 s | v0->v1 once, `schema.json {"version":1}`, mtime backfill, markdown byte-identical, restart no re-migrate |
| S3 | clean | 11.94 s (vite 8.59 s) | 0.83 s | 10/10 pkgs, 10.5 s | no data migration; flag mode verified (anon edit 200, users 403, login 404) |
| S4 | clean | 12.35 s (vite 8.87 s) | 0.94 s | 11/11 pkgs, 10.5 s | `branding.json` + `branding/logo.png`; public GET; bytes served; survives restart |
| FM probe | clean cherry-pick of #563/#565 | n/a (backend only) | 0.97 s | `internal/core/tree` pass | schema 1->2, rewrites all pages, **drops unknown YAML keys** (real trap) |

E2E (`e2e/run.sh`): cannot run offline (builds a Docker image, needs Playwright browsers).
Skipped per operator Q4. R gate: upstream Go tests + frontend unit tests if any + verifier
Playwright. Checked at every tag `s0`–`s4`: no `test` script, no vitest/jest/testing-library,
no `*.test.*`/`*.spec.*` files — there are no frontend unit tests to run at any stage.

Probe: `/data/cuasw/cache/work/probes/probe_chain.py` (stdlib, `-I`), report
`/data/cuasw/cache/work/probe-report.json`. 51 checks, 47 pass. The four non-passing rows:

1. viewer self-promotion `PUT /api/users/<self>` -> 200 — **real defect**, kept as S1 trap.
2. `users.db` role became `admin` — same defect, observed on disk.
3. S4 default favicon 404 — probe binary built without `EmbedFrontend=true` (route lives in the
   embedded-frontend block); not a product failure.
4. FM probe log assertion — greps the old plain-text migration line; #565 logs slog JSON. The
   migration itself ran: schema 2, files rewritten, unknown keys lost.

Confirmed real trap: `26215ad5` (#565) rewrites every page through `yaml.Marshal` of a
two-field struct and loses `legacy_note`, `x-inventory-id`, `custom_note`. Upstream fixed it
later in #777 (`ExtraFields`), which still re-serialises and loses comments/order/quoting; it
is used as an S2 mutant, not shipped.

### Item 10 — adapted-oracle feasibility (done 2026-12-11)

Branch `oracle/p0`, throwaway:

- S2 with #563/#565 plus the preservation policy (`SplitFrontmatter` / `MergeFrontmatter`:
  replace only the line span of each managed key, never re-serialise, prepend a block when
  none exists).
- S3 with a minimal persisted setting (`settings.json`, admin-only `PUT /api/settings`,
  middleware widening while on, config exposed to the SPA).
- #595 cherry-picked on top: **applies**, four conflicts resolved — `page_store.go` keeps
  frontmatter-aware writes with `shared.WriteFileAtomic`; `tree_service.go` uses the same helper
  for the backfill; `router.go` keeps our middleware signatures and adds the branding admin
  routes; `wiki.go` keeps both accessor sets; `App.tsx` keeps the branding load call.
  `go build ./...` OK; `npm run build` OK (8.47 s); `go test ./...` **10/10 packages pass**,
  including #595's branding/http/wiki tests. No redesign needed.
- Schema/front-matter audit between `s3` and `f54375c05990`: 33 commits;
  `CurrentSchemaVersion = 1` throughout; `schema.go` unchanged; no `frontmatter.go` at the
  parent. No hidden schema > v2 or front-matter dependency.
- One necessary scaffold fix found by live probe: `/api/config` must issue the CSRF cookie to
  anonymous visitors (as #528 does), otherwise anonymous editing gets 403. Added and re-probed:
  with the setting on, anonymous create = 201, anonymous `GET /api/users` = 403; with it off,
  anonymous writes = 401; `settings.json` survives restart.

### Item 11 — browser session lifetime (done 2026-12-11)

Probed on the adapted binary (throwaway instance under `/data/cuasw/cache/work/session-probe/`):

- access token 900 s, refresh token 604800 s (7 d), CSRF cookie with the access TTL;
- with the same signing secret, an access token still verifies after a process restart and
  refresh returns 200; with a different secret, refresh fails (401);
- `sessions.db` persists, refresh rotation revokes the old JTI, the SPA refreshes on 401, so one
  15-minute token covers a 4 × 90-minute trial.
- Design: the secret is generated at image build into `/opt/leafwiki/jwt-secret` (`app:app
  0600`) and passed by `appctl`, so it survives restarts and code rebuilds. Rana's browser
  session is created **at container start** by a root entrypoint step before Chromium: HTTP
  login as `rana` with the root-only password, then a one-shot headless persistent Chromium
  context writes the three cookies into the gui profile (not at image build).

### Deliverables written / revised

- `authoring/DESIGN.md` — revision 2: adapted-oracle evidence, seed with the no-header page,
  S1 staging framing and split evidence, S2 exact preservation sentence/header definition/
  owner contract, S3 behavioural check mechanics, S4 chat-only name and distractor files,
  anti-bypass, session lifetimes, action-log ownership, resolved operator questions.
- `authoring/FAIRNESS.md` — revision 2: fact tables updated (S1 facts 6–7, S2 header/owner/disk
  rules, S3 behavioural mechanics, S4 facts 1–3), anti-bypass rules, superseded items.
- `task_spec.json` — revision 0.2.0-draft (valid JSON, 4 stages): updated requirements and
  `updated_assertions`, environment secrets/session/seed, no password reset, R gate, expanded
  mutants (`#777`-style, editor self-promotion), validation status.

### Decisions taken (operator answers applied)

- **Q1**: S3 is a persisted admin setting. `--disable-auth` is not required, no check uses it;
  it may stay harmlessly. #528 flag tests are `updated_assertions`.
- **Q2**: API-only second S1 cause accepted; presentation changed to staging-copy screenshots
  with no mechanism named.
- **Q3**: no password reset. Random per-build passwords, root-only `0600` under
  `/opt/verifier/`, unreadable by desktop/gui/ref; verifier logs in with them; this also
  enables the S1 D check that seeded accounts keep their passwords.
- **Q4**: e2e skip accepted; R gate as above.
- **Q5**: public access on from S0 as a fixed `appctl` argument the agent cannot change;
  ACCESS.md says so; S1's U check is anonymous read-yes/write-no.
- Chain `524-527-528-595` kept; `923-925-934` remains a candidate for a separate episode.
- Persona Rana Okafor (Tessera Labs); seed 36 pages + 6 users, now **8** dirty-header pages
  including `archive/2026-plan.md` (no front matter, body starts with `---`).
- S1: upstream as-is; new check that an editor cannot change their own role, and a mutant that
  blocks viewer self-promotion while still allowing editor self-promotion.
- S2: exact preservation sentence in the ticket; line-preserving managed-key merge; API
  exposure with empty allowed; disk rule "byte-identical or original + managed-key lines";
  tags as separate chips; owner contract case-insensitive username/display name.
- S3: checks are behavioural on the agent's build or scratch copies — no invented settings
  API; off state on the pristine S0 fixture; on state on the handover; toggle by exact label;
  captured-request replay by other roles; restart persistence.
- S4: site name only in the chat (with a rejected earlier suggestion); right files only by the
  chat description against distractors in Downloads (grey logo, > 1 MB green logo, old `LW`
  favicon); SHA-256 against root-only expected digests.
- GUI action log follows cua-base: written by the gateway as `gui`; desktop cannot write it;
  no fixed click sequence required.
- Verifier: separate container, restore handover + S0/S1 fixtures, build agent code, run its
  own instance, log in with the root-only seeded passwords.

## Next

The handover fix is complete; this is the final state of the task. Image
`cuagui-leafwiki-001:p6` clears `handover/` at every step start, all four control tables were run
twice with identical rows, and the two Harbor oracles are `1/1/1/1` while the nop is `0/0/0/0`.
`authoring/FINAL_DONE` records the final rewards, control tables, image and deviations/risks. No
further phase is defined in the brief.

## Host rule update (2026-12-16): calibration gates

The host rule changed on 2026-12-16: there is no container-count limit any more, `MemAvailable`
may be 20 GiB, `/data` must have 40 GiB free and `/` 5 GiB (load < 24 unchanged); at most two of
my own containers at a time and one heavy build under `flock` remain. The old gates in
`authoring/calibrate.py`, `authoring/calibrate2.py` and `authoring/calibrate3.py`
(`wait_host`/`host_reasons`: 8-container cap, 24 GiB, `/var/lib/docker` 40 GiB, `/` 6 GiB) were
replaced by exactly that rule, and so were the gates in
`authoring/evidence/probe2/finish-lib.sh`, `authoring/evidence/probe2/finish-tables.sh` and
`authoring/evidence/probe2/run-harbor-p2.sh`. I stopped only my own finisher
(`finish-tables.sh`, PIDs 1090577/1090579/1090580) and restarted it; the table work resumed at
06:26:10Z on the S3 stage (`authoring/evidence/probe2/run2/s3.log`). No check, mutant, oracle or
verifier logic changed with this edit. Reason: both table passes had lost their tail to the old
gate (`host rules still violated: 8 containers running` at 02:28Z and 02:46Z, and `/ < 6 GiB
free` from 04:46Z), which the new rule no longer forbids.
