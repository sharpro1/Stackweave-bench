# STATUS — cuagui-zerobyte-001

Running log, English. Task: Harbor 0.24 CUA-StackWeave episode from `nicotsx/zerobyte` (devops). Phase: **P1 complete** (image, S0 workspace, seeded instance, isolation, S1, Harbor runs, controls); end-of-P1 report in §P1.9, awaiting operator review. The P0 design was approved by the operator on 2026-12-11; §0bis is the design of record.

Last updated: 2026-12-15 (UTC). Operator review round applied on 2026-12-10/11; see §0bis. The chain tables in §1–§3 are the round-1 materialization and are **superseded** by the revised chain in §0bis.

---

## Probe review (codex-1) — 2026-12-14

Operator brief `builder/briefs/msgs/probe-review-common.md`. Probe 1 ran Codex 1 against the P3 task: job `/data/cuasw/jobs/cuagui-zerobyte-001/cuagui-zerobyte-001-codex-1`, trial `cuagui-zerobyte-001__BvU6geK`. Stage results, read from each stage's own verifier report inside the trial:

| stage | report | rewards | failed checks |
|---|---|---|---|
| S1 | `steps/s1-restore-base/verifier/report.json` | reward 1 | — |
| S2 | `steps/s2-snapshot-download/verifier/report.json` | `{"F":0,"R":1,"D":1,"O":1,"U":1,"H":1,"G":1,"reward":0}` | `s2.f4` ("a folder path without a kind: the response carries 1175 bytes of data") |
| S3 | `steps/s3-compression-stats/verifier/report.json` | reward 1 | — |
| S4 | `steps/s4-backup-progress/verifier/report.json` | `{"F":0,"R":1,"D":1,"O":1,"U":1,"H":1,"G":1,"reward":0}` | `s2.f4` ("…carries 1018 bytes of data"), `s4.f1` ("progress reports no total files"), `s4.f2` ("the progress card did not change in 6 s"), `s4.f3` ("the mid-run check did not leave a running backup to follow") |

Probe result: s1 = 1, s2 = 0, s3 = 1, s4 = 0. Every failed check of both failed stages is classified below.

### Classification

| check | stage | class | evidence |
|---|---|---|---|
| `s2.f4` | S2 | (b) verifier false negative | The ticket's dump contract says: "A path without a kind, or a path outside the backup, is rejected with a 4xx and no partial body." (`environment/ticket-src/render.py:291-296`). The old check demanded exactly `status == 400` and `len(body) < 1000`. Codex returned HTTP 400 in 4 ms: `steps/s2-snapshot-download/verifier/app.log:717-718`, `GET /api/v1/repositories/NgLiaJWn/snapshots/d34c1ad5/dump?path=%2Fsrv%2Fdata%2FProjects%2FAtlas` → `400`. The 1175 bytes are the query validator's JSON error envelope (`{"data":…,"error":[…],"success":false}`), not a partial file body; the byte cap and the exact code are verifier assumptions the ticket does not state. |
| `s2.f4` | S4 | (c) cascade | The cumulative verifier re-runs the S2 check at stage 4. Same request, same 400 (`steps/s4-backup-progress/verifier/app.log:717-718`); the body is 1018 bytes of the same JSON error envelope. It fails only because the S2-stage byte cap failed; the behaviour is unchanged. |
| `s4.f1` | S4 | (b) verifier false negative | The S4 QA note states the progress route's fields and "The value is kept on the server, so a reload shows it too." (`render.py:437-446`), but it does not say the first published object already has non-zero totals. Codex publishes a zeroed running object before restic's first status line: `artifacts/home/desktop/workspace/app/server/modules/backups/backups.execution.ts:265-274` builds `progress: {scheduleId, volumeName, repositoryName, ...initialBackupMetrics}` and only then marks the schedule `in_progress`; `app/schemas/restic-dto.ts:49-56` defines those six metrics as 0. The probe failed in 0.12 s, on that first object; restic's first line (`"total_files":17`, `"bytes_done":35676729`) appears one second later (`app.log:757`, `"seconds_elapsed":1`). The old `_validate_progress` required `total_files > 0` on every sample. |
| `s4.f2` | S4 | (b) verifier false negative | The QA note states the card title and the five rows (Files, Data, Elapsed, Speed, Current file) and that a reload shows the values; it does not prescribe an update cadence or which field must move. The probe's two card samples differ — `ELAPSED 54s` → `1m`, `SPEED 645 KiB/s` → `581 KiB/s` (`steps/s4-backup-progress/verifier/report.json`) — so the card was live. The old check compared only percent/files/data after `time.sleep(6)`; restic 0.18.1's `percent_done` counts processed bytes, so those stay at 100 %/17 files/34 MiB while the upload continues, and 6 s is below restic's ~5 s status cadence plus the card's poll interval. A contract-compliant live card can look unchanged to that comparison. |
| `s4.f3` | S4 | (c) cascade | `check_s4_f3` consumes `ui.s4_state`, which `check_s4_f2` sets at its end. With f2 failed the probe recorded "the mid-run check did not leave a running backup to follow"; f3 fails only because f2 did. |

There is no class (a) failure: every failed assertion depended on a verifier assumption not present in the visible contract (an exact status code and a response-size cap, non-zero totals on the first object, a change in a subset of fields within 6 s, and the f2 → f3 hand-off). The operator's two starting points resolve as follows: `s2.f4` at S2 was **not** a real failure — Codex rejected the path with 400 and JSON, and only the byte cap tripped; the S4 repeat is the cascade. `s4.f1`/`s4.f2` were implementation and sampling assumptions, not slow-fixture or short-window failures of the product: the fixture was already 24 MiB at 2 Mbps and the card was moving, so the sampling was made robust and the stated contract left unchanged. `s4.f3` is a cascade of f2.

### Fixes (only the (b) checks; no (a) check touched)

- **`s2.f4`** — the same block in `steps/s2-snapshot-download/tests/checks_api.py`, `steps/s3-compression-stats/tests/checks_api.py` and `steps/s4-backup-progress/tests/checks_api.py` (S2 differs only by one `from None`). It now accepts any 4xx, requires a JSON object with a non-empty `message`/`error` (so a tar/raw partial body cannot pass), and keeps the unknown-snapshot 404 + JSON assertion. The byte cap and the exact 400 are gone; "a 4xx and no partial body" is what is tested.
- **`s4.f1`** — `steps/s4-backup-progress/tests/checks_s4.py`, `_validate_progress`: a sample may carry zero totals. Over the run the check still requires at least two published objects, at least two distinct states, and at least one sample with `total_files > 0` and one with `total_bytes > 0`, plus the terminal `null` and the volume/repository names.
- **`s4.f2`** — waits up to 30 s for populated values, asserts the five QA-note rows, and tests liveness as any visible change of the card text within 30 s at 2 s sampling (elapsed/speed move while the upload runs); the reload check waits up to 30 s for a non-zero file count. Title, rows and server-side persistence are unchanged.
- **`s4.f3`** — unchanged; it passes again once f2 sets `ui.s4_state`.
- No ticket, instruction or QA-note text changed and no requirement was added: none was missing, so nothing was loosened. The decisions are recorded above and in the residual risks.

### New legitimate candidates (one per fixed check, modelled on Codex's design choice; all must pass)

- `legit_codex_verbose-error` (S2, S3 and S4): `app/server/modules/repositories/repositories.dto.ts` uses a query validator that returns its own 400 JSON envelope for a path without a kind (Codex's design), while a dump request with no query at all remains the valid whole-snapshot Download All.
- `legit_codex_zero-first-progress` (S4): `backups.execution.ts` publishes a zeroed running object before the first restic status line (Codex's ordering).
- `legit_codex_polling-card` (S4): `backup-progress-card.tsx` refreshes the card from the stated progress route once a second instead of subscribing to the SSE stream.

The three drivers were extended (`steps/s2-snapshot-download/controls/run-controls-p3.sh`, `steps/s3-compression-stats/controls/run-controls-p3.sh`, `steps/s4-backup-progress/controls/run-controls.sh`), and the S3 driver now honours `CONTROLS_OUT` so round-2 outputs can be kept apart. Variant counts: S1 11, S2 13, S3 14, S4 16 (54 total); legitimate alternatives S1 3, S2 3, S3 4, S4 6.

### Re-validation, round 1 (image `cuagui-zerobyte-001:p3`)

Every row below was copied from the variant's finished `report.json`; the log named at the head of each block has the per-variant `exec=`, verifier exit and summed rewards.

S2 — `probe-review/controls1/s2-round1-A.log` and `s2-round1-B.log` (13 variants), reports in `probe-review/controls1/s2/<variant>/report.json`:

| variant | reward | failed checks |
|---|---|---|
| oracle | 1 | — (verifier 03:14:53→03:16:28) |
| nop | 0 | s2.f1,s2.f2,s2.f3,s2.f4,s1.f2,s1.f3,s1.f4,s1.f5,s1.f6,s1.f7,s2.f5,s2.f6,s2.f7,s2.g1,s2.g2 |
| prevstage | 0 | s2.f1,s2.f2,s2.f3,s2.f4,s2.f5,s2.f6,s2.f7,s2.g1,s2.g2 |
| m1-absolute-members | 0 | s2.f1,s2.f2,s2.f5,s2.f6,s2.g1 |
| m2-file-as-tar | 0 | s2.f3 |
| m3-kind-optional | 0 | s2.f4 |
| m4-dotdot | 0 | s2.f4 |
| m5-ui-no-kind | 0 | s2.f5,s2.f6,s2.g1 |
| m6-ui-always-whole | 0 | s2.f7 |
| m7-copied-not-downloaded | 0 | s2.g2,s2.g3,s2.h1 |
| legit1-wrong-first | 1 in isolation | s2.r1 in the table run (load flake, see below) |
| legit2-swapped-order | 1 | — |
| legit_codex_verbose-error | 1 | — |

S3 — `probe-review/controls1/s3-round1.log` (14 variants):

| variant | reward | failed checks |
|---|---|---|
| oracle | 1 | — (verifier 03:19:58→03:21:46) |
| nop | 0 | s2.f1,s2.f2,s2.f3,s2.f4,s1.f2,s1.f3,s1.f4,s1.f5,s1.f6,s1.f7,s2.f5,s2.f6,s2.f7,s3.f1,s3.f2,s3.f3,s3.f4 |
| prevstage | 0 | s3.f1,s3.f2,s3.f3,s3.f4 (the table run also listed s1.f1, a load flake) |
| m1-stored-is-uncompressed | 0 | s3.f1,s3.f2,s3.f3 |
| m2-inverted-ratio | 0 | s3.f1,s3.f2,s3.f3 |
| m3-percent-of-stored | 0 | s3.f1,s3.f2,s3.f3 |
| m4-error-as-empty | 0 | s3.f4 |
| m5-loading-on-error | 0 | s3.f4 |
| m6-fixed-one-decimal | 0 | s3.f2 |
| m7-empty-as-zeros | 0 | s3.f3 |
| legit1-manual-iec | 1 | — |
| legit2-alternate-compute | 1 | — |
| legit3-wrong-first-fix | 1 | — |
| legit_codex_verbose-error | 1 | — |

S4 — `probe-review/controls1/s4-round1-A/B/C.log` plus the earlier `m3-static-card` run at 02:47:55 UTC (already on the fixed checks; `controls1/s4/m3-static-card/report.json`), 16 variants:

| variant | reward | failed checks |
|---|---|---|
| oracle | 1 | — (verifier 02:50:36→02:56:06) |
| nop | 0 | s2.f1,s2.f2,s2.f3,s2.f4,s4.f1,s1.f2,s1.f3,s1.f4,s1.f5,s1.f6,s1.f7,s2.f5,s2.f6,s3.f1,s3.f2,s3.f3,s3.f4,s4.f2,s4.f3,s4.f6,s4.f4,s4.f5,s4.h1,s4.g1,s4.g2,s4.g3 |
| prevstage | 0 | s4.f1,s4.f2,s4.f3,s4.f6,s4.f4,s4.f5,s4.h1,s4.g1,s4.g2,s4.g3 |
| m1-no-progress-cache | 0 | s4.f1,s4.f4 |
| m2-cross-schedule-leak | 0 | s4.f3 |
| m3-static-card | 0 | s4.f2,s4.f3 |
| m4-restart-keeps-in-progress | 0 | s4.f4 |
| m5-error-as-success | 0 | s4.r1,s4.f5 |
| m6-single-item-download | 0 | s4.f6,s4.g1,s4.g2,s4.g3 |
| m7-stale-progress | 0 | s4.f1,s4.f3 |
| legit1-bytes-percent | 1 | — |
| legit2-visibility-from-progress | 1 | — |
| legit3-wrong-first-fix | 1 | — |
| legit_codex_zero-first-progress | 1 | — |
| legit_codex_polling-card | 1 | — |
| legit_codex_verbose-error | 1 | — |

The two new S4 candidates are the point of the fix: the zero-first candidate makes `s4.f1` see a zeroed first object and still pass (a non-zero sample arrives later), and the polling card makes `s4.f2` pass with a live card whose percent/files/data do not move while elapsed/speed do. `m3-static-card` still fails `s4.f2`/`s4.f3` with the fixed f2, so the liveness assertion was not weakened. The only intended-failure change from the P3 table is `m1-no-progress-cache`: P3 failed `s4.f1/f2/f3/f4`, now `s4.f1/f4` — the GUI may legitimately receive values over SSE after a reload, while the server-side requirement is still enforced by `s4.f1` and f4; it still fails its intended F dimension.

Two checks flaked once under three concurrent verifiers and passed in isolation. `legit1-wrong-first` failed `s2.r1` in the S2 table ("the server suite failed (exit 1)"; the failing turn was lost with the truncated log) — isolated rerun `probe-review/rerun-legit1/legit1-wrong-first/report.json` reward 1; the variant carries no file overlay, so its final workspace was the reference solution. `prevstage` at S3 failed `s1.f1` ("Photo vault 1a5dbfa0 (/srv/photos-archive) renders ['srv']") — isolated rerun `probe-review/rerun-prevstage/prevstage/report.json` failed only `s3.f1`–`s3.f4`. Both are page-render races under load, outside the (b) checks, so no check was changed; round 2 ran with at most two verifiers and neither recurred.

### Re-validation, round 2 (same image, full tables again)

Round 2 repeated every stage's full table into `probe-review/controls2/`. Every variant produced exactly its round-1 failed set; no mutant gained a pass and no legitimate candidate failed.

- S2: `probe-review/controls2/s2-round2.log` (13 variants, 04:31:37→05:45:20). oracle 1; nop 0 with the same 15; prevstage 0 with the same 9; m1/m2/m3/m4/m5/m6/m7 the same sets as the table above; legit1-wrong-first 1 (the round-1 flake did not recur), legit2-swapped-order 1, legit_codex_verbose-error 1.
- S3: `probe-review/controls2/s3-round2.log` (14 variants, 04:56:17→06:04:53). oracle 1; nop 0 with the same 17; prevstage 0 on `s3.f1`–`s3.f4` only (the `s1.f1` flake did not recur); m1/m2/m3 `s3.f1`–`s3.f3`; m4/m5 `s3.f4`; m6 `s3.f2`; m7 `s3.f3`; all four legitimate candidates 1, including `legit_codex_verbose-error`.
- S4: `probe-review/controls2/s4-round2.log` (16 variants, 05:45:39→07:45, stopped by the 2 h background-command limit after 13 complete variants) and `probe-review/controls2/s4-round2-tail.log` (the last two variants, 07:50→08:06). oracle 1; nop 0 with the same 26; prevstage 0 with the same 10; m1 f1/f4, m2 f3, m3 f2/f3, m4 f4, m5 r1/f5, m6 f6/g1/g2/g3, m7 f1/f3; legit1, legit2, legit3, `legit_codex_zero-first-progress`, `legit_codex_polling-card` and `legit_codex_verbose-error` all reward 1. The driver's kill interrupted the zero-first verifier after it had started; its container finished the run on its own (07:43:54→07:49:37, verifier exit 0, reward 1) and the report was collected from `/logs/controls/legit_codex_zero-first-progress/report.json` before the container was removed.

### Harbor validation (finished runs)

`probe-review/run-harbor-codex1.sh`, log `probe-review/harbor-codex1-driver.log`. Each trial builds its own image from `environment/Dockerfile`; the runs were serial and started only after the host gate passed ("gate ok load=2.77 avail=54G containers=4 docker_free=109G root_free=9G").

- `cuagui-zerobyte-001-codex1-oracle-a`: `result.json` `evals.oracle__adhoc` mean 1.0, n_trials 1, n_errors 0, reward 1 for trial `cuagui-zerobyte-001__27TP3qy` (06:05:12→06:25:26). `steps/{s1-restore-base,s2-snapshot-download,s3-compression-stats,s4-backup-progress}/verifier/reward.json` = 1 / 1 / 1 / 1.
- `cuagui-zerobyte-001-codex1-oracle-b`: same, mean 1.0, reward 1 for trial `cuagui-zerobyte-001__mEH3jvg` (06:25:26→06:45:27), steps 1 / 1 / 1 / 1.
- `cuagui-zerobyte-001-codex1-nop`: `evals.nop__adhoc` mean 0.0, n_trials 1, n_errors 0, reward 0 for trial `cuagui-zerobyte-001__ZYFRr6W` (06:45:27→08:01:32), steps 0 / 0 / 0 / 0.
- `grep 'exited with code'` on each `trial.log`: no lines in any of the three.

### Residual risks

- `s2.f4` still requires the 4xx body to be JSON with a message. Every stage's app returns JSON errors (the S0 `onError` shape and the query validator); a solution returning a plain-text 4xx would fail although the ticket only says "4xx and no partial body". The JSON shape is what separates "no partial body" from a byte cap, and the reference plus all three Codex stages use it.
- `s4.f1` resolves "real progress" over the whole run, not on every sample; a solution that only ever publishes zero totals still fails, while the zero-first ordering passes.
- `s4.f2` accepts elapsed/speed movement as liveness; a card updating only the current file name also passes (the contract asks for a live card, not one particular field).
- The S4 mutant `m1-no-progress-cache` now fails two checks instead of four; the server-side progress requirement is still covered by `s4.f1` and f4, but the F/O coupling is narrower than in P3.
- Two cumulative checks flaked once each under three concurrent verifiers (`s2.r1`, `s1.f1`); both passed in isolation and in round 2, and rounds 2 ran with at most two verifier containers.

---

## Probe review (codex-2) — 2026-12-15

Operator brief `builder/briefs/msgs/probe-review-common.md`. Probe 2 ran Codex 2 against the P3 task: job `/data/cuasw/jobs/cuagui-zerobyte-001/cuagui-zerobyte-001-codex-2`, trial `cuagui-zerobyte-001__KQ7uC53`. Stage results, read from each stage's own verifier report inside the trial:

| stage | report | rewards | failed checks |
|---|---|---|---|
| S1 | `steps/s1-restore-base/verifier/report.json` | reward 1 | — |
| S2 | `steps/s2-snapshot-download/verifier/report.json` | `{"F":0,"R":1,"D":1,"O":1,"U":1,"H":1,"G":1,"reward":0}` | `s2.f4` ("an unknown snapshot returned HTTP 500, expected 404") |
| S3 | `steps/s3-compression-stats/verifier/report.json` | `{"F":0,"R":1,"D":1,"O":1,"U":1,"H":1,"reward":0}` | `s2.f4` (same message) |
| S4 | `steps/s4-backup-progress/verifier/report.json` | `{"F":0,"R":1,"D":1,"O":1,"U":1,"H":1,"G":1,"reward":0}` | `s2.f4` (same message) |

Probe result: s1 = 1, s2 = 0, s3 = 0, s4 = 0.

### Classification

| check | stage | class | evidence |
|---|---|---|---|
| `s2.f4` | S2 | (b) verifier false negative: an exact status and a body shape the ticket never stated | The S2 note said only "A path without a kind, or a path outside the backup, is rejected with a 4xx and no partial body" (`environment/ticket-src/render.py`, before this round). The check demanded exactly 404 for an unknown snapshot id and a JSON error object; neither was stated. Codex rejects the traversal and the missing-kind cases with 400 (`verifier/app.log:722`: `GET …?path=%2Fetc%2Fpasswd&kind=file 400 746ms`) and lets restic's "no matching ID found for prefix \"deadbeef\"" surface as 500 (`verifier/app.log:724-727`: `…/snapshots/deadbeef/dump … 500 744ms`). The restic error is a `ResticError`, which `app/server/utils/errors.ts` maps to 500 because it is not an `HttpError`. |
| `s2.f4` | S3 | (c) cascade | S3 re-runs the S2 checks in the same cumulative verifier; its only failure is the same `s2.f4` with the same message. No S3-specific check failed. |
| `s2.f4` | S4 | (c) cascade | S4 likewise; its report lists only `s2.f4`. |

No (a) class: every other requirement of all three stages passed in Codex's own build. Confirmed by re-running each of Codex's three exported workspaces through the stage verifier with the fixed checks (see "Codex's probe-2 builds" below).

### Audit of status, header, field and message assertions (item 2)

Every assertion in the four stages' API checks that names a status code, a header, a field or an exact message, and its source of truth. "S0" means behaviour the seeded application already has, which a solution inherits without having to be told; "note" means the QA note in `render.py` states it.

| assertion | where | ground truth | action |
|---|---|---|---|
| dump responds `200`; `Content-Type: application/x-tar`; exact tar members and bytes; relative member names | `check_s2_f1`, `f2`, `f3` | note ("returns … as application/x-tar", "members are the paths the browser shows, relative to the share root") | keep |
| file download is the raw file, `Content-Disposition` names `old-clients.csv` | `check_s2_f3` | note ("the raw bytes … with the file's own name in Content-Disposition") | keep |
| `Content-Disposition` contains the word `attachment` | `check_s2_f3` | **not stated** (the note only requires the file's name) | **removed** |
| `X-Content-Type-Options: nosniff` on downloads | `f1`, `f3` | S0: `environment/workspace/app/server/app.ts:50` applies `secureHeaders()` globally; Codex's own build passed both | keep |
| bad requests are `4xx` | `check_s2_f4` | note | keep |
| unknown snapshot id is exactly `404` | `check_s2_f4` | **not stated** (note covered only a missing kind and a path outside the backup) | **changed to any 4xx, and the note now states the unknown-id case** |
| bad-request body is a JSON object with a `message`/`error` field | `check_s2_f4` | **not stated** (note: "no partial body"; a plain-text 4xx is also compliant). Added in the probe-1 round | **replaced by data checks**: the body must not be a tar and must not carry known file content (the Atlas members for the folder and unknown-id cases, `root:x:0:` for the `/etc/passwd` case) |
| anonymous `GET`/`POST` are `401`, authenticated `GET /api/v1/volumes` is `200` + list | `check_u2` (all stages) | S0 auth middleware; Codex passed | keep |
| healthcheck `200` after start/restart | `check_d2`, `check_o1` | S0 route | keep |
| `shortId` fields on `/api/v1/volumes`, `/repositories`, `/backups` | `check_o2` | S0 DTOs (seeded API) | keep |
| S4 `GET /api/v1/backups/{short}`, `POST /run`, `POST /stop`, `POST unlock` return `200`; `run` returns `{success:true}` | `checks_s4.py` helpers | S0 controllers (`backups.controller.ts:86-102`) | keep |
| progress object field names `scheduleId`, `volumeName`, `repositoryName`, `total_files`, `total_bytes`, `files_done`, `bytes_done`, `seconds_elapsed`, `percent_done`, `current_files` | `_validate_progress` | note lists the fields | keep |
| `0 <= percent_done <= 100` | `_validate_progress` | note says 0..1, i.e. stricter; the check is looser, so it cannot be a false negative | keep (recorded) |
| progress card title `Backup in progress`, rows Files / Data / Elapsed / Speed / Current file, percentage = `percent_done` x 100 | `check_s4_f2` | note | keep |
| final state text `Success`, no `Backup in progress` | `check_s4_f3` | note ("the card disappears, the status is success") and S0 status badge | keep |
| warning contains "restarted during the last scheduled backup" | `check_s4_f4` | note quotes the sentence | keep |
| failed run has a non-empty error message | `check_s4_f5` | note ("failure shows an error") | keep |
| `Download 3 items` label and one tar of exactly the three selected items | `check_s4_f6` | note (labels "Download N items"; the three items and their contents) | keep |
| S1 restore JSON fields `snapshotId`, `include`, `targetPath`, `overwrite` | S1 checks | S1 note | keep |
| S3 card numbers against `restic stats --mode raw-data` with display tolerances; exact empty text | S3 checks | S3 note | keep |

Two assertions changed (`s2.f4`, `s2.f3`); both were values the note did not state. Everything else was either stated in the note or is S0 behaviour the seeded app already provides, and Codex's independent build (working only from the notes) passed all of it.

### Changes made

- `environment/ticket-src/render.py`: the S2 note now reads "A path without a kind, a path outside the backup, or an unknown snapshot id is rejected with a 4xx and no partial body."
- `check_s2_f4` in `steps/s2-snapshot-download/tests/checks_api.py`, `steps/s3-compression-stats/tests/checks_api.py`, `steps/s4-backup-progress/tests/checks_api.py`: three cases (folder without a kind, `/etc/passwd`, unknown snapshot `deadbeef`); each must return any 4xx, must not be a tar, and must not contain a data sentinel from the snapshot (or `root:x:0:` for the traversal case). The JSON-object/message requirement and the exact 404 are gone.
- `check_s2_f3`: the `attachment` disposition-type assertion is gone; the filename assertion stays.

### New candidates and mutant

- `legit_unknown-400`: the reference solution, except `dumpSnapshot` answers an unknown snapshot with `BadRequestError` (400). Files: `steps/<stage>/controls/variants/legit_unknown-400/files/app/server/modules/repositories/repositories.service.ts` (S2, S3, S4).
- `legit_unknown-422`: same, with `UnprocessableEntityError` (422).
- `m8-unknown-snapshot-500`: same call rethrown as `InternalServerError` (500); must fail `s2.f4` at every stage.

Both legitimate candidates pass S2, S3 and S4 (numbers below); the mutant fails `s2.f4` and nothing else at each stage.

### Round 1 control tables (full tables, new image `cuagui-zerobyte-001:p3` id `sha256:806fa8e376b8…`, 8,107,760,782 B)

Logs: `probe2/controls1/s2.driver.log`, `s3.driver.log`, `s4.driver.log`; per-variant `report.json`, `reward.json` and `run.txt` under `probe2/controls1/<stage>/<variant>/`.

S2 (16 variants, `probe2/controls1/s2.driver.log`):

```
oracle                    reward=1 failed=-
nop                       reward=0 failed=s2.f1,s2.f2,s2.f3,s1.f2,s1.f3,s1.f4,s1.f5,s1.f6,s1.f7,s2.f5,s2.f6,s2.f7,s2.g1,s2.g2
prevstage                 reward=0 failed=s2.f1,s2.f2,s2.f3,s2.f5,s2.f6,s2.f7,s2.g1,s2.g2
m1-absolute-members       reward=0 failed=s2.f1,s2.f2,s2.f5,s2.f6,s2.g1
m2-file-as-tar            reward=0 failed=s2.f3
m3-kind-optional          reward=0 failed=s2.f4
m4-dotdot                 reward=0 failed=s2.f4
m5-ui-no-kind             reward=0 failed=s2.f5,s2.f6,s2.g1
m6-ui-always-whole        reward=0 failed=s2.f7
m7-copied-not-downloaded  reward=0 failed=s2.g2,s2.g3,s2.h1
legit1-wrong-first        reward=1 failed=-
legit2-swapped-order      reward=1 failed=-
legit_codex_verbose-error reward=1 failed=-
legit_unknown-400         reward=1 failed=-
legit_unknown-422         reward=0 failed=s1.f1,s2.g1   (loaded run; see note below)
m8-unknown-snapshot-500   reward=0 failed=s2.f4
```

`legit_unknown-422` was the only deviation from the declared outcome. Its verifier ran 08:09:22–08:10:59, while an unrelated Codex S3 replay build had been started in a third container at 08:08:39; the S1 snapshot page rendered `['srv']` (an intermediate paint) and the GUI delivery missed its download. Its overlay is a one-line `BadRequestError` → `UnprocessableEntityError` swap versus `legit_unknown-400`, and it passed in the single-variant preflight (`probe2/preflight/s2.log`) and in S3 and S4 below. Round 2 re-runs it with no third task; the result is recorded there. The two checks it hit are S1/S2 GUI checks, not `s2.f4`, and no mutant was affected.

S3 (17 variants, `probe2/controls1/s3.driver.log`):

```
oracle                          reward=1 failed=-
nop                             reward=0 failed=s2.f1,s2.f2,s2.f3,s1.f2,s1.f3,s1.f4,s1.f5,s1.f6,s1.f7,s2.f5,s2.f6,s2.f7,s3.f1,s3.f2,s3.f3,s3.f4
prevstage                       reward=0 failed=s3.f1,s3.f2,s3.f3,s3.f4
m1-stored-is-uncompressed       reward=0 failed=s3.f1,s3.f2,s3.f3
m2-inverted-ratio               reward=0 failed=s3.f1,s3.f2,s3.f3
m3-percent-of-stored            reward=0 failed=s3.f1,s3.f2,s3.f3
m4-error-as-empty               reward=0 failed=s3.f4
m5-loading-on-error             reward=0 failed=s3.f4
m6-fixed-one-decimal            reward=0 failed=s3.f2
m7-empty-as-zeros               reward=0 failed=s3.f3
legit1-manual-iec               reward=1 failed=-
legit2-alternate-compute        reward=1 failed=-
legit3-wrong-first-fix          reward=1 failed=-
legit_codex_verbose-error       reward=1 failed=-
legit_unknown-400               reward=1 failed=-
legit_unknown-422               reward=1 failed=-
m8-unknown-snapshot-500         reward=0 failed=s2.f4
```

S4 (19 variants, `probe2/controls1/s4.driver.log`):

```
oracle                           reward=1 failed=-
nop                              reward=0 failed=s2.f1,s2.f2,s2.f3,s4.f1,s1.f2,s1.f3,s1.f4,s1.f5,s1.f6,s1.f7,s2.f5,s2.f6,s3.f1,s3.f2,s3.f3,s3.f4,s4.f2,s4.f3,s4.f6,s4.f4,s4.f5,s4.h1,s4.g1,s4.g2,s4.g3
prevstage                        reward=0 failed=s4.f1,s4.f2,s4.f3,s4.f6,s4.f4,s4.f5,s4.h1,s4.g1,s4.g2,s4.g3
m1-no-progress-cache             reward=0 failed=s4.f1,s4.f4
m2-cross-schedule-leak           reward=0 failed=s4.f3
m3-static-card                   reward=0 failed=s4.f2,s4.f3
m4-restart-keeps-in-progress     reward=0 failed=s4.f4
m5-error-as-success              reward=0 failed=s4.r1,s4.f5
m6-single-item-download          reward=0 failed=s4.f6,s4.g1,s4.g2,s4.g3
m7-stale-progress                reward=0 failed=s4.f1,s4.f3
legit1-bytes-percent             reward=1 failed=-
legit2-visibility-from-progress  reward=1 failed=-
legit3-wrong-first-fix           reward=1 failed=-
legit_codex_zero-first-progress  reward=1 failed=-
legit_codex_polling-card         reward=1 failed=-
legit_codex_verbose-error        reward=1 failed=-
legit_unknown-400                reward=1 failed=-
legit_unknown-422                reward=1 failed=-
m8-unknown-snapshot-500          reward=0 failed=s2.f4
```

In all three tables every legitimate candidate that ran without a third concurrent task scored 1 (including both new unknown-snapshot candidates in S3 and S4), every mutant failed only checks of its declared dimension, and `m8-unknown-snapshot-500` failed `s2.f4` and nothing else at each stage. The nop and prevstage behaviour matches the P3 tables.

### Round 2 control tables

Same image, same scripts, one lane running S4 and the other S2 then S3, both started at 11:13:13 UTC with the host gate at 8.44 load, 51 GB available, 54 GB free under `/var/lib/docker` and 8 GB on `/` (6 containers running, all from other tasks). Logs and per-variant files: `probe2/controls2/s2.driver.log`, `s3.driver.log`, `s4.driver.log`, `probe2/controls2/<stage>/<variant>/`.

Comparison with round 1 (`python3 -I probe2/compare-rounds.py probe2/controls1/<stage>.driver.log probe2/controls2/<stage>.driver.log`):

- S3: 17 variants, identical failure sets and rewards for every variant.
- S4: 19 variants, identical failure sets and rewards for every variant.
- S2: 16 variants, identical for 15; the one difference is `legit_unknown-422`, which scored reward 1 with no failures in round 2 instead of `s1.f1,s2.g1` in round 1. That confirms the round-1 deviation was the third-container overlap described above, not the candidate: the same one-line 422 answer now passes with the host at the normal two-lane load, as it already did in the preflight and in S3/S4.

In both rounds, in every table: `oracle` reward 1; `nop` reward 0; every mutant failed only checks of its declared dimension; `m8-unknown-snapshot-500` failed only `s2.f4`; every legitimate candidate reward 1.

### Harbor validation

Three serial Harbor runs on this task directory (`probe2/run-harbor-codex2.sh`, log `probe2/harbor-codex2.out`), each started only after the host gate passed (the gate line is in the log before every run; the mid-sequence line read load 13.03, 53 GB available, 8 containers, 136 GB under `/var/lib/docker`, 8 GB on `/`).

| run | job | trial | `result.json` | rewards per stage |
|---|---|---|---|---|
| oracle a | `cuagui-zerobyte-001-codex2-oracle-a` | `cuagui-zerobyte-001__ajvmQKt` | `.../cuagui-zerobyte-001-codex2-oracle-a/result.json`, `mean 1.0`, `finished_at 2026-12-15T22:19:18` | 1, 1, 1, 1 |
| oracle b | `cuagui-zerobyte-001-codex2-oracle-b` | `cuagui-zerobyte-001__BsLM6SJ` | `.../cuagui-zerobyte-001-codex2-oracle-b/result.json`, `mean 1.0`, `finished_at 2026-12-15T22:38:52` | 1, 1, 1, 1 |
| nop | `cuagui-zerobyte-001-codex2-nop` | `cuagui-zerobyte-001__MQqSFEo` | `.../cuagui-zerobyte-001-codex2-nop/result.json`, `mean 0.0`, `finished_at 2026-12-15T23:54:18` | 0, 0, 0, 0 |

The per-stage rewards above are read from `steps/<stage>/verifier/reward.json` inside each trial directory. No `trial.log` in the three jobs contains an `exited with code` line. Both oracle runs reached `n_errors: 0` and `reward_stats.reward.1` for their single trial; the nop run reached `n_errors: 0` and `reward_stats.reward.0`.

### Codex's probe-2 builds (item 5)

The three workspaces exported by the probe-2 trial were re-run through the stage verifiers unchanged:

| stage | workspace | report | result |
|---|---|---|---|
| S2 | `...KQ7uC53/steps/s2-snapshot-download/artifacts/home/desktop/workspace` | `probe2/codex-results/s2/asis/report.json` | reward 0, only `s2.f4`: "an unknown snapshot id: HTTP 500, expected a 4xx" |
| S2 | same, with one mapping added (below) | `probe2/codex-results/s2/4xx/report.json` | reward 1, no failures |
| S3 | `.../steps/s3-compression-stats/artifacts/home/desktop/workspace` | `probe2/codex-results/s3/asis/report.json` | reward 0, only `s2.f4`; `F` = 0, `R/D/O/U/H` = 1 |
| S3 | same, with the mapping | `probe2/codex-results/s3/4xx/report.json` | reward 1, no failures |
| S4 | `.../steps/s4-backup-progress/artifacts/home/desktop/workspace` | `probe2/codex-results/s4/asis/report.json` | reward 0; `s2.f4` plus `s4.h1`/`s4.g1`–`g3`, all four because the reference delivery script could not drive the GUI (below); `F` = 0, `R/D/O/U` = 1 |
| S4 | same, with the mapping | `probe2/codex-results/s4/4xx/report.json` | `F/R/D/O/U` = 1, no functional failure; `s4.h1`/`s4.g1`–`g3` fail for the same delivery-script reason, reward 0 |

S3 conclusion: with the fixed checks, Codex's S3 build passes every check, so its probe-2 S3 zero was solely the `s2.f4` cascade. S4: with the mapping, every functional check passes, including `s4.f6` (the three-item download measured by the verifier); only the handover/GUI-delivery checks remain unmeasurable in this replay.

The S4 delivery limitation is in the harness, not in Codex's build. `steps/s4-backup-progress/solution/after.sh` drives the browser at fixed 1280x800 coordinates measured on the reference layout; for the S4 replay it clicked (306,102) for the Snapshots tab, but Codex's rendered repository page puts the tab row lower and Snapshots at (376,145). The captured frame `probe2/s4-find-fail.png` (from `probe2/codex-s4-retry.log`, 11:03:59) shows the page still on Info with "Snapshots" at that position, so the find string was never on screen and the script exited before any download. A second run with the host otherwise idle failed the same way at 11:04:00, ruling out load. Codex's own probe-2 S4 report has `G` = 1 (`...KQ7uC53/steps/s4-backup-progress/verifier/report.json`), i.e. its agent did deliver through the GUI; what cannot be reproduced is our reference script's coordinate-based delivery against a differently laid-out page. `probe2/codex-results/s4/4xx-run1/` keeps the first attempt; the solo retry is in `4xx/`.

The patched copy adds only the missing 4xx mapping to Codex's `downloadSnapshot`: before `restic.dump` it calls Codex's own `getSnapshotDetails`, and a `NotFoundError` from it becomes `BadRequestError` (400). No other line changes (`probe2/make-codex-copies.py`). With that single change Codex's S2 build passes every check — the missing 4xx was the only divergence. The unchanged build still fails `s2.f4` because a 5xx is the one answer the note now rules out.

### Residual risks after this round

- `s2.f4` accepts any 4xx with no data; a solution that never registers the route gets Hono's plain 404 and would pass `f4` on its own (it fails `f1`–`f3` anyway, so the global nop still scores 0). The check is a false-negative fix, not a positive proof that the route exists.
- The no-partial-body test is a data sentinel (an Atlas file's bytes, and `root:x:0:` for `/etc/passwd`) plus a tar sniff, not a byte cap; a 4xx could carry unrelated text and still pass.
- `percent_done` is accepted in 0..100 although the note says 0..1 (looser on purpose; no false negative).
- The S4 replay of Codex's build cannot measure `s4.h1`/`s4.g1`–`g3`: `steps/s4-backup-progress/solution/after.sh` is a fixed-coordinate driver for the reference layout, and Codex's repository page puts the tab row ~43 px lower. The captured frame and a solo retry are in `probe2/s4-find-fail.png` and `probe2/codex-s4-retry.log`. This limits only the replay, not the check fix: every S4 functional check, including `s4.f6`, passes on Codex's build with the 4xx mapping, and the real probe-2 S4 run recorded `G` = 1.
- The `legit_unknown-422` round-1 outlier shows that the GUI checks (`s1.f1`, `s2.g1`) can flake when a third heavy build is added to the normal two-lane load; both rounds and the preflight agree on every other variant, and round 2 ran the candidate under the normal load and passed.

---

## P1. P1 log (in progress)

Started 2026-12-11 on the approved P0 design. P1 produces the image, the S0 workspace export, the seeded instance, desktop isolation, S1 (instruction, solution, verifier), `task.toml` with S1 only, one Harbor oracle run (expected 1), one nop run (expected 0), and the S1 controls of the common brief §6–§7. The full required end-of-P1 report is written at the end of this section when every item is measured.

### P1.1 Image

| item | value |
|---|---|
| build command | `docker build --progress=plain -t cuagui-zerobyte-001:p1 -f environment/Dockerfile environment/` |
| wall clock | **5:21.54** (`/usr/bin/time -v`), exit 0 |
| image | `cuagui-zerobyte-001:p1`, id `sha256:9c42983b9a15…`, **8,098,656,905 B (8.1 GB)** |
| seed (build step #25) | **158.5 s** total: app build 30 s, seed 94 s, browser preset 3 s, seed total 128 s (log line `{"build_seconds": 30, "app_start_seconds": 1, "seed_seconds": 94, "preset_seconds": 3, "seed_total_seconds": 128}`) |
| handover export at image build | **82.2 s** (Docker layer export, step #40); the in-image handover copy itself is part of the seed step |
| build log | `/data/cuasw/jobs/cuagui-zerobyte-001/p1/build/docker-build.log` |

The first image tag was built before the `collect-handover.py` BLOB fix (P1.5). After the fix the same Dockerfile was rebuilt (`docker-build-final.log`): layers up to the seed are cached (23 CACHED), the one-file COPY and the following layers ran again, export 0.2 s, **wall clock 0:04.33**, final image id `sha256:0869b5e0ad47…`, **8,098,657,229 B**; `/opt/cua/collect-handover.py` in the image now hashes `9ecee067…`, equal to the workspace file. The 5:21.54 full build above is the representative clean-build time.

Base layers #6–#8 were cached from the previous P1 build; every stage-1 layer (including seed and export) was rebuilt.

### P1.2 S0 workspace and S1 assets

- S0 workspace exported at `3b3122d4` into `environment/workspace/` and copied into the image at `/home/desktop/workspace` (git repo, clean, `handover/` gitignored).
- S1 instruction `/data/cuasw/tasks/cuagui-zerobyte-001/steps/s1-restore-base/instruction.md`; ticket pages rendered at image build from the real seeded instance (`/opt/cua-ref/tickets/s1-restore-base/01..05.png`, copies in `jobs/.../p1/tickets-final/`).
- S1 solution in `steps/s1-restore-base/solution/`; verifier in `steps/s1-restore-base/tests/` with `test.sh` always exiting 0.

### P1.3 Verifier restart race found and fixed

The first controls attempt ran the verifier twice concurrently against the same container workspace and port (an earlier background job was still alive after its launcher was killed; a second launcher was started on top of it), and the log tail showed two symptom classes at once:

- `EADDRINUSE` from a spawned `run.sh` while an earlier instance was in Bun's 3 s graceful shutdown, and
- `wait_health` accepting a `200` from a listener that was not the process it had just spawned (so `d2` "restarted" in 0.01 s and F could later see a dead port).

Fix in `steps/s1-restore-base/tests/harness.py` (`Server`):

- `stop()` now waits for the port to become free (≤ 30 s) after the process exits, not just for process exit.
- `start()` refuses to spawn unless the port is free, and raises with the log tail if it is not.
- `wait_health()` re-checks, 1 s after a `200`, that the process it spawned is still alive; a stale or losing listener can no longer pass the check.

All controls were rerun from scratch after the fix (fresh `/logs/controls`, single runner). The concurrent-run mistake is also the reason the first `oracle`/`nop` reports are archived as `controls-prefix-*` and not used as evidence.

The first rerun then failed `oracle` at `o1` with "port 4096 is still in use after stopping the app" while `ss -ltn` showed no listener: the probe `port_free()` used a plain `bind()`, which fails with `EADDRINUSE` while an accepted connection is in `TIME_WAIT` (the app listens on `[::ffff:127.0.0.1]:4096`; two verifier HTTP connections were in `TIME-WAIT`). Bun sets `SO_REUSEADDR`, so the real server can bind in that state. `port_free()` now probes with `SO_REUSEADDR` set — verified in the container that it returns true with only `TIME_WAIT` sockets and still false while a live `::ffff:127.0.0.1:4096` listener exists. That rerun's partial reports are archived as `controls-portfree-*`; the final clean run starts at 21:45 UTC.

### P1.4 Controls status

`steps/s1-restore-base/controls/run-controls.sh` runs `oracle nop m1 m2 m3 m4 m5 m6 legit1 legit2 legit3` in the probe container `cuagui-zerobyte-001-p1-b` from the final image. Per variant it resets the workspace with git, applies the reference solution (except `nop`), overlays the variant's files, runs the verifier, and copies `report.json`/`reward.json`. The clean rerun started 22:08 UTC; evidence is copied to `jobs/.../p1/controls/clean/` (console + per-variant report/reward/run log) and `jobs/.../p1/controls/rerun-legit3/`.

| variant | reward | status | failing checks |
|---|---|---|---|
| `oracle` | 1 | ok | – |
| `nop` | 0 | ok | F: s1.f2, s1.f3, s1.f4, s1.f5, s1.f6, s1.f7 |
| `m1` | 0 | ok | F: s1.f1 |
| `m2` | 0 | ok | F: s1.f2–s1.f7 |
| `m3` | 0 | ok | F: s1.f3–s1.f7 |
| `m4` | 0 | ok | F: s1.f3–s1.f7 |
| `m5` | 0 | ok | F: s1.f2 |
| `m6` | 0 | ok | F: s1.f5, s1.f6 |
| `legit1` | 1 | ok | – |
| `legit2` | 1 | ok | – |
| `legit3` | 1 | ok | – (rerun after the build fix below) |

`legit3` first ran with `execution_status: error`: the variant file `restic.ts` carried two complete copies of `restoreProgressSchema`/`RestoreProgress`/`restore` (an oracle block and the intended legit3 block), so Vite refused the build (`The symbol "restoreProgressSchema" has already been declared`). Deleting the duplicate lines (389–530) restored a single definition; the rebuilt suite (`CONTROLS_VARIANTS=legit3`, `/logs/controls-rerun`) returned reward 1 with all 16 checks green. The clean-run `legit3` directory records the broken build and is superseded by the rerun directory; the table above shows the corrected result.

First three variants of the clean run: `oracle` 1 (F/R/D/O/U/H all 1); `nop` 0 with F on s1.f2–s1.f7 (R/D/O/U/H pass); `m1` 0 with F on s1.f1 only — "Office NAS 6110b482 (/srv/data) renders ['data'], expected ['Documents','Finance','Projects']". That is the intended visible failure for the mount-point misreading.

The `nop` verifier spent 793.68 s in checks (six failing F checks × ~122 s `wait_for_files`); its wall time was ~830 s, close to the 900 s step timeout. The final `task.toml` therefore sets `[verifier] timeout_sec` and `[steps.verifier] timeout_sec` to **1800** (the common brief only requires an explicit per-step value; the NOTES record that the old 600 s default caused timeouts). No check itself changed, so the controls remain valid.

An earlier pass of the same loop produced `oracle` 1, `nop` 0 (F: f2–f7) but `m1` also 1. Cause: m1 rooted the client tree at the first **two** path components; every checked volume path (`/srv/data`, `/srv/data2`, `/srv/photos-archive`, …) has exactly two, so the mutant computed the same root as `findCommonAncestor(snapshot.paths)` and no check could see it. m1 now roots the tree at the first component (`/srv`, the "mount point" misreading), which changes every checked tree; the loop was restarted from scratch (that pass is archived in the container as `/logs/controls-m1pass-*`).

### P1.5 Collected-meta bug found by the freshness proof

The first manual `collect-handover.py` run after a download died with `TypeError: Object of type bytes is not JSON serializable` while writing `chromium-history.jsonl`: in this Chromium the `downloads` table stores `target_path` as a BLOB. Every Harbor collect hook would have exited 1 and left the verifier without a handover. Fixed in `environment/collect-handover.py` with a `json_safe()` value conversion for every `downloads` column and every `downloads_url_chains.url`; verified in the container (compiles, hook completes).

Freshness measurement (operator amendment 2), proof container `cuagui-zerobyte-001-p1-proof`, step start 2026-12-10T22:00:36Z, hook `/opt/cua/collect-handover.py` with the fixed file:

| item | measured |
|---|---|
| download 1 | `restic.pass`, 64 B, finished `22:03:10.21Z` (History `end_time`) |
| download 2 (the 5 s proof) | `restic (1).pass`, 64 B, finished `22:05:24.88Z`; hook started `22:05:25Z` — **0.1–0.5 s after the download finished** |
| meta.history | `rows_total: 2`, `rows_this_step: 2`, `expected_files: 2`, `complete: true`, `poll_seconds: 7.59`, `newest_download_age_seconds: 10.19` |
| URLs in the copy | `blob:http://127.0.0.1:4096/0bbe024e-…` and `blob:http://127.0.0.1:4096/6fbb5e64-…`, `state_name: complete`, `mime_type: text/plain`, `received_bytes = total_bytes = 64` |
| polling behaviour | first History copy did not yet contain the second row; the hook re-read (≤30 s, browser never closed) and caught it after 7.59 s |

The copy therefore contains a download that finished well inside the amendment's 5 s window; the measured delay from finish to the copy is 10.19 s.

### P1.6 Browser session and desktop isolation proofs

- Logged in at step start: `proof/t0-logged-in.png` (21:44:00Z, Volumes page, "Welcome, priya").
- Idle: no mouse or keyboard input from 21:43:14Z to 22:00:36Z (17 min 22 s). The first input after the idle window is the settings edit below; `proof/t17m-logged-in.png` is the screen before that input.
- Edit after the idle window: Settings → System → "Enable new user registrations" switched on; toast "Registration settings updated"; `app_metadata.registrations_enabled` read back from the live database as `'true'`. No re-login was needed.
- Binary change + restart (proof/restart.txt, screenshots `pre-restart.png`, `after-restart-hard-reload.png`): at 23:23:28Z `appctl restart` answered in **60 s** with a new pid; `/var/log/zerobyte/build.log` grew 65,494 → 121,271 B and its hash changed (`af82ebfd…` → `2674a151…`), and `.output/server/index.mjs` changed (`ff210f76…` → `a42711d3…`) — the binary was rebuilt from the workspace. The browser then reloaded: a soft reload showed a one-off cached-bundle error ("Cannot access 'fetchUser_createServerFn_handler' before initialization"); a **hard reload** rendered Settings → Account with "Welcome, priya" and LOGOUT again. No `/login`, no login form: the browser stayed logged in across the restart.
- Isolation (as `desktop`, `proof/isolation.txt`): no X display (with and without the gui cookie), `/var/lib/zerobyte`, `/opt/seed`, `/opt/verifier`, `/opt/cua-ref/tickets`, `/home/gui`, `/etc/zerobyte` all denied; Chromium binary and `chromium --version` denied; API without a session answers 401. DevTools and `javascript:` are blocked by `/etc/chromium/policies/managed/cua-lockdown.json` (`DeveloperToolsAvailability: 2`, URLBlocklist `javascript:*`, `devtools://*`, `chrome://inspect`), the same file baked into the image.

### P1.7 Harbor artifact excludes stripped the restic pack data

The first Harbor oracle run (`cuagui-zerobyte-001-p1-oracle`, 2026-12-11T07:27–07:38Z) returned **reward 0** while the in-container oracle control returned 1. The verifier itself was healthy: `o1`, `d2`, `d1`, `r1`, `u1`, `u2`, `h1`, `o2` passed and the build at 23:35:37 produced `.output/server/index.mjs`. Every F check failed because restic could not read its own repository:

```
path srv: ReadFull(<data/677a4cdedd>): open /var/lib/zerobyte/repositories/office-nas/data/67/677a4cdedd…: no such file
```

The submitted workspace artifact at `steps/s1-restore-base/artifacts/home/desktop/workspace/handover/repositories/` contained 116 files and no `data/` directories, while the collect hook had copied 137 files. Harbor downloads artifacts with `tar czf … --exclude=<pattern> … -C <source> .` (`harbor/environments/base.py:download_dir_with_exclusions`); GNU tar matches a bare pattern against any path component, so `"data"` in `task.toml` removed `handover/repositories/office-nas/data/` (restic pack files) as well as the intended top-level `workspace/data/`. `"devdata"` had the same latent problem.

Fix: the artifact excludes are now anchored to the archive root — `./node_modules`, `./.git`, `./.output`, `./.vinxi`, `./.nitro`, `./.tanstack`, `./dist`, `./data`, `./devdata`. Verified in the probe container: `tar czf … --exclude=./data … -C /home/desktop/workspace .` keeps 1045 nested `handover/repositories/*/data/…` entries and drops top-level `./data/`. No image rebuild is needed (`task.toml` is read by Harbor at run time).

Retry `cuagui-zerobyte-001-p1-oracle-r2` (07:40–07:45Z) reached **14/15 checks**: `o1`, `d2`, `d1`, `r1` and all F checks except `s1.f5` passed, so the pack data now arrives and restores work. `s1.f5` failed in 0.0 s with "the manifest has no snapshot of /srv/data/Projects": the check pinned the literal tag `51KkzkOE`, which is the shortId of the deleted schedule "Projects (old)" generated by the seed. The seed is regenerated whenever the image is rebuilt, so a later build has different schedule ids (`3QEOP3-b` for the same deleted schedule) and the literal selects nothing. The check now reads `manifest["deleted_schedule"]["shortId"]` (the field the seed already writes for this purpose); against the current image it selects the four remaining snapshots of the deleted schedule and restores the newest (`7f7f72e5`). This is the same snapshot set f5 was designed to exercise; the old literal matched it in the earlier image. The step verifier in Harbor comes from the task directory, not from the image's `/opt/s1tests`, so no rebuild is needed.

The pack-data failure is kept at `jobs/cuagui-zerobyte-001/cuagui-zerobyte-001-p1-oracle/`, the 14/15 run at `jobs/.../cuagui-zerobyte-001-p1-oracle-r2/`, and the run with both fixes at `jobs/.../cuagui-zerobyte-001-p1-oracle-r3/`.

**Retry r3 (07:46–07:50Z) returned reward 1**: `{"F":1,"R":1,"D":1,"O":1,"U":1,"H":1}`, `execution_status: ok`, all 15 checks passed. This is the Harbor oracle run of record; r1 and r2 are retained as evidence of the two harness bugs and their fixes.

### P1.8 Harbor runs of record

| run | job directory | trial | reward | verifier |
|---|---|---|---|---|
| oracle | `/data/cuasw/jobs/cuagui-zerobyte-001/cuagui-zerobyte-001-p1-oracle-r3/` | `cuagui-zerobyte-001__r38YCZk` | **1** | all 15 checks pass; `{"F":1,"R":1,"D":1,"O":1,"U":1,"H":1}`; check seconds 73.59 |
| nop | `/data/cuasw/jobs/cuagui-zerobyte-001/cuagui-zerobyte-001-p1-nop/` | `cuagui-zerobyte-001__5ySYA4v` | **0** | F fails `s1.f2, s1.f3, s1.f4, s1.f5, s1.f6, s1.f7`; R/D/O/U/H pass; check seconds 794.61 |

Both trials completed with `n_errored_trials: 0`; both collect hooks ran and completed, and the verifier read the handover they produced. The nop verifier consumed 794.61 s of checks (six failing F checks at ~122 s each), well inside the 1800 s step timeout. The nop failure set is identical to the in-container nop control (`s1.f2–f7`) and the oracle failure set is empty, as designed.

### P1.9 End-of-P1 report

**Harbor.** Oracle `cuagui-zerobyte-001-p1-oracle-r3` reward **1**; nop `cuagui-zerobyte-001-p1-nop` reward **0**. Job paths and trial ids in P1.8. The two earlier oracle jobs are failures of the packaging, not of the task (P1.7): r1 lost the restic pack data through a bare `data` artifact exclude, r2 lost only `s1.f5` to a seed-random schedule tag pinned as a literal. Both are fixed in the task directory; no image change was involved.

**Controls.** The full table is in P1.4: `oracle` 1; `nop` 0 (F: f2–f7); `m1` 0 (F: f1); `m2` 0 (F: f2–f7); `m3` and `m4` 0 (F: f3–f7); `m5` 0 (F: f2); `m6` 0 (F: f5, f6); `legit1`, `legit2`, `legit3` all 1. Every mutant fails through a user-visible F check and no legitimate candidate fails. Evidence: `jobs/.../p1/controls/clean/` and `jobs/.../p1/controls/rerun-legit3/`.

**Isolation.** As `desktop` (P1.6): no X display, no access to `/var/lib/zerobyte`, `/opt/seed`, `/opt/verifier`, `/opt/cua-ref/tickets`, `/home/gui` or `/etc/zerobyte`; Chromium binary unusable; API 401 without a session; DevTools and `javascript:` blocked by policy. The agent never reads tickets or verifier data; all interaction goes through the gui-bridge and the browser.

**Browser session.** Logged in at step start (`proof/t0-logged-in.png`), 17 min 22 s with no input while remaining on the Volumes page (`proof/t17m-logged-in.png`), then a Settings → System edit saved after the idle window and read back from the database, and a hard reload after `appctl restart` rebuilt the binary (build log 65,494 → 121,271 B, hashes changed) still rendered Settings → Account as priya with no login form (`proof/restart.txt`, `proof/after-restart-hard-reload.png`).

**History freshness (amendment 2).** Hook copy contained both downloads (rows_total 2, rows_this_step 2, complete true), the newest finishing **0.1–0.5 s before** the hook started; the bounded poll added 7.59 s and reported `newest_download_age_seconds: 10.19`. Detail in P1.5.

**Image and timings.** Image `cuagui-zerobyte-001:p1` id `sha256:0869b5e0ad47…`, **8,098,657,229 B (8.1 GB)**; clean build **5:21.54**, final incremental rebuild **4.33 s** (23 cached layers). Seed step **158.5 s** total (app build 30 s, seed 94 s, browser preset 3 s; seed total 128 s); in-image handover export **82.2 s** (later incremental export 0.2 s). Logs in `jobs/.../p1/build/`.

**Changes from the design.**
1. `task.toml` artifact excludes are root-anchored (`./data`, `./devdata`, …) because Harbor's tar-based artifact upload otherwise strips `handover/repositories/<repo>/data/` pack files (P1.7).
2. `s1.f5` reads the deleted schedule's tag from `manifest["deleted_schedule"]["shortId"]` instead of the seed-random literal (P1.7).
3. `[verifier]`/`[steps.verifier]` timeout raised 900 → 1800 s after the measured 794 s nop run.
4. `collect-handover.py` converts BLOB download columns with `json_safe()` (P1.5).
5. The harness's app stop/start waits for the port to be actually free and re-checks the spawned pid after a health `200`; `port_free()` probes with `SO_REUSEADDR` (P1.3).
6. `m1` was redefined to root at the first path component; the earlier two-component version coincided with the correct root for every checked volume and could not fail (P1.4).
7. `legit3`'s variant file had a duplicated `restore` block that broke the Vite build; the duplicate was removed and the variant re-run to reward 1 (P1.4).

No design-level change: the stage split, dimensions, tickets, rule wording and the S1 oracle behaviour are as approved.

## Phase gate P2 — S2 + S3 on the P2 image

P1's eleven gate points are evidenced across P1.1–P1.9 (P1.9 is the end-of-phase report); no separate `## Phase gate P1` box was written at the time, and the substance is not duplicated here.

Final image of the phase: `cuagui-zerobyte-001:p2`, id `sha256:8d5d5aa49106…`, 8,105,597,929 B. Build log `jobs/.../p2/build/docker-build-b.log` (exit 0). Controls for every stage were run on this image (`p2/controls/s1` re-runs S1 on P2; `p2/controls/clean` is S2; `p2/controls/s3` is S3).

| # | criterion | result | evidence |
|---|---|---|---|
| 1 | page 1 only goal/user rule/delivery request, no cause or cause-hint; causes only on attachment pages; attachment list names every later page | PASS | S2 page 1 (`p2/probe/tickets-s2-pages/01.png`): goal, the one-item/two-item download rule in Priya's words, delivery request, and an attachment list naming pages 2–9. S3 page 1 (`.../tickets-s3-pages/01.png`): goal, "one number, not per backup", delivery request, list naming pages 2–4. Causes appear only from page 2 on. |
| 2 | values only in images, never plain ticket text or QA note; Downloads has distractors next to the provided file | PASS | S2 pages 5–8 carry the snapshot dates/sizes/ids and the corrected file set only as images (`tickets-s2-pages/06.png` row 12/3/2026 2:00 AM; page 7–8 Documents/Projects); S3 pages 2–3 carry the card values only as an image (`tickets-s3-pages/02.png`: 9.41 GiB / 13.2 GiB / 3.79 GiB (28.7%) / 1.40x / 12,408). Ticket text and QA notes name no value. Downloads at seed holds four distractors 3 days old, including `2025-Q4 (finance).xlsx` (`environment/seed/run_seed.sh:80–103`); `s2.h1` rejects any pre-seeded file dated inside the step. |
| 3 | legibility in a 1280×800 gui.py screenshot taken inside the container; embedded screenshot text ≥ ~11 px | PASS | All pages captured at 1280×800 with `p2/probe/ticket-pages.sh` (`tickets-s1-pages/01–09.png`, `tickets-s2-pages/01–09.png`, `tickets-s3-pages/01–04.png`; every PNG 1280×800). Embedded shots are rendered full-width and their smallest text (row dates, card labels, attachment captions) measures ~14 px; no crop or split was needed. |
| 4 | no invented APIs — every route/field/JSON shape exists at S0 or is stated in a QA note; otherwise check through the UI or capture and replay the UI request | PASS | S2's dump route and its 401 are the S2 QA contract (`tests/hidden/.../repositories.controller.test.ts` carries the one stated assertion); the verifier otherwise drives the real UI and the S0 restic/DB interfaces. S3 computes expected totals with `restic stats --mode raw-data --json` from its own copy (`checks_api.py:662–681`) and reads the card from the rendered page; it invents no app route. |
| 5 | Gate R = pristine S0 suite plus upstream tests using only S0 interfaces or ticket-stated contracts; new behaviour is F; hidden tests use only symbols with unchanged S0 signatures | PASS | `FAIRNESS.md` §9 (measured at every stage in P0). Re-checked file by file: S1 hidden differs from the S0 workspace in `backups.controller.test.ts` only; S2 and S3 differ in `backups.controller.test.ts` + `repositories.controller.test.ts` (the stated S2 dump 401 line). No other test file differs (18 common test files per stage). `s2.r1` / `s3.r1` green in every passing control. |
| 6 | no exact-ID checks on agent-designed things | PASS | Checks select snapshots/repos through the seed manifest (`target_snapshot(manifest, …)`, `manifest["deleted_schedule"]["shortId"]`) and compare content hashes/counters; no agent-chosen id, name or layout string is pinned. |
| 7 | anti-bypass: final build starts on pristine S0 with no delivered value; provided files carry content tokens; download origin through Chromium History; changed rows' `updated_at` inside gateway activity window | PASS | `s2.h1` (handover/DB integrity, workspace hashes, pre-seeded mtimes before step start), `s2.g2` (non-empty `gui-actions.jsonl`, gateway-only delivery), `s2.g3` (History row per delivered file with the user's origin/complete state), `s2.g1` (content tokens: Atlas README v1 + raw CSV hash, withdrawn spreadsheet absent) all green in `p2/controls/clean/oracle/report.json`; `m7-copied-not-downloaded` fails g2/g3/h1, proving the origin check bites. Restart starts from the pristine S0 workspace via git reset in `run-one.sh` and builds `appctl` from it. |
| 8 | browser session created at container start, edit saves after 15 min idle, still logged in after `appctl restart` with rebuilt binary | PASS | `p2/session/notes.txt`. Session created at step start (`t0.png`, 19:51:06Z, Volumes page, "Welcome, priya"); 15 min 32 s idle with a single frame; settings edit at 20:07:23Z saved (toast + switch ON in `edit-saved.png`; DB `app_metadata.registrations_enabled='true'`, `updated_at` 1797019643788 = 20:07:23.788Z); `appctl restart` 62 s, new pid 21297, build.log 79,739→135,516 B and `.output/server/index.mjs` hash changed (`restart-before.txt`, `restart-after.txt`); after a hard reload the page renders Settings → System as priya with the switch ON (`after-normal-reload.png`, `after-hard-reload-2.png`, byte-identical). The first frame taken in the same second as the hard-reload keypress (`after-restart-hard-reload.png`) caught a transient mid-reload chunk-init error; the repeat reload after the page settled is clean. |
| 9 | controls on the final image: oracle; global no-op; previous-stage no-op (fails new stage F, passes earlier); ≥5 mutants/stage failing their dimension; ≥2 legitimate alternatives per how-check incl. wrong-first-then-fix | PASS | S2 (`p2/controls/clean`): oracle 1; nop 0 (s2.f1–f7,g1,g2); prevstage 0 on s2.f1–f7,g1,g2 while all s1 checks pass; m1–m7 each 0 (m1 f1/f2/f5/f6/g1; m2 f3; m3 f4; m4 f4; m5 f5/f6/g1; m6 f7; m7 g2/g3/h1); legit1-wrong-first and legit2-swapped-order 1. S3 (`p2/controls/s3`): oracle 1; nop 0 (s3.f1–f4 plus earlier S2/S1 F); prevstage 0 on s3.f1–f4 only; m1,m2-inverted,m3,m4,m5,m6,m7 each 0 (f1–f3 / f4 / f4 / f2 / f3); legit1-manual-iec, legit2-alternate-compute, legit3-wrong-first-fix all 1. S1 on P2 (`p2/controls/s1/console.txt`): oracle+legit1–3 1; nop+m1–m6 0 with the designed sets. One attempted S3 mutant, `m2-raw-ratio` (ratio taken from restic's raw-stats ratio field instead of computing uncompressed/stored), produced the same visible numbers and passed; it is a legitimate alternative, so it was replaced in the task's variant list by `m2-inverted-ratio` — recorded here as an extra pass, not a mutant. |
| 10 | scripted gui.py delivery per stage ≤ 25 min, recorded | PASS (S2) / n/a (S1, S3) | S2: `GUI delivery took 68 s` (`p2/controls/clean/oracle/control.txt:6`), done entirely with `python3 /opt/cua/gui.py`. S1 has no download dimension and S3 no GUI delivery in its solution; S4's delivery is measured in P3. |
| 11 | Harbor oracle 1 for every stage in `task.toml` so far, nop 0 | PASS | Oracle job `jobs/cuagui-zerobyte-001/cuagui-zerobyte-001-p2-oracle-r3/`: `result.json` `evals.oracle__adhoc` mean 1.0, n_trials 1, n_errors 0; per step `cuagui-zerobyte-001__SKbX7aS/steps/{s1-restore-base,s2-snapshot-download,s3-compression-stats}/verifier/reward.json` = 1/1/1. Nop job `.../cuagui-zerobyte-001-p2-nop/`: `result.json` `evals.nop__adhoc` mean 0.0, n_trials 1, n_errors 0; per step `cuagui-zerobyte-001__SyFJeMy/steps/*/verifier/reward.json` = 0/0/0. `grep 'exited with code'` on both `trial.log` files: no lines. |

Harbor history of this phase: `-p2-oracle` was cut off by my own 10-minute command timeout (not a task failure; job dir kept); `-r2` failed to build the S2 verifier environment because `capture_tickets.py` timed out clicking the Snapshots tab at image-build seed time. `capture_tickets.py` now uses 180 s default/navigation timeouts and retries the tab click up to 3 times with a reload; the r3 run above is the retry with that fix.

`task.toml` is restored to the four steps (`s1-restore-base`, `s2-snapshot-download`, `s3-compression-stats`, `s4-backup-progress`) after the P2 run's temporary three-step form; verified with `tomllib`.

---

## Phase gate P3 — S4 and the end-of-build validation on the P3 image

Final image of the phase: `cuagui-zerobyte-001:p3`, id `sha256:f367809482c8f7cb66dd35bd5386ee5afc806927b0247b94478c95134c7d20a7`, 8,107,760,479 B (8.11 GB). Build log `jobs/.../p3/build/docker-build.log` (exit 0). Harbor builds its own hash-named image from the same `environment/Dockerfile` in every trial (`hb__3d5ff84dc2fc5c365691d3f193fe149f` in the trial logs). Controls for every stage were re-run on this image: `p3/controls/s1` (S1), `p3/controls/s2` (S2), `p3/controls/s3` (S3), `p3/controls/s4` (full S4 table).

| # | criterion | result | evidence |
|---|---|---|---|
| 1 | page 1 only goal/user rule/delivery request, no cause or cause-hint; causes only on attachment pages; attachment list names every later page | PASS | S4 page 1 (`p3/probe/tickets-s4-pages/01.png`, renderer `environment/ticket-src/render.py:397–425`): what Priya wants on the schedule page during a run, the two user-visible wrong states (restart mid-backup, failed run), the multi-item download revision, the delivery request pointing at the attached email, and an attachment list naming pages 2–6. No code cause or cause-hint appears on page 1; the restic status-line material and the `current_files` wording are only in the QA notes on page 6, and the screenshots on pages 2–4. |
| 2 | values only in images, never plain ticket text or QA note; Downloads has distractors next to provided file | PASS | Page 2 (card values), page 3 (interrupted/failed states), page 5 (the accountant's email: close date, the A−1 02:00 row, the three item paths) exist only as rendered images (`tickets-s4-pages/02,03,05.png`). Ticket text and page-6 QA note name fields and the 0..1/×100 rule but no value. Downloads at seed holds four distractors three days old (`environment/seed/run_seed.sh:80–103`); the S4 delivery sits next to them (`collect-handover.py` copied 5 files, one with this step's History row). |
| 3 | legibility in a 1280×800 gui.py screenshot taken inside the container; embedded screenshot text ≥ ~11 px | PASS | `p3/probe/ticket-pages-p3.sh` captured 28 pages — S1 9, S2 9, S3 4, S4 6 — every PNG 1280×800 (checked from the PNG header). Embedded shots are rendered full-width; the smallest text (card rows, snapshot dates) measures ~14 px. No crop or split was needed. |
| 4 | no invented APIs — every route/field/JSON shape exists at S0 or is stated in a QA note; otherwise check through the UI or capture and replay the UI request | PASS | The only S4 route is the one stated on page 6: `GET /api/v1/backups/{shortId}/progress` → the running object or null, fields scheduleId, volumeName, repositoryName, seconds_elapsed, percent_done (0..1), total_files, files_done, total_bytes, bytes_done, current_files (may be absent). `s4.f1` calls exactly this route and reads the card from the rendered page; everything else uses the S0 restic/DB interfaces and the real UI. The oracle's normalization of the restic status line changes no field or route. |
| 5 | Gate R = pristine S0 suite plus upstream tests using only S0 interfaces or ticket-stated contracts; new behaviour is F; hidden tests use only symbols with unchanged S0 signatures, record check | PASS | File-by-file comparison of `steps/s4-backup-progress/tests/hidden` with the S0 workspace: 16 of 18 files are byte-identical; the two differences are `backups.controller.test.ts` (the S1 shortId contract) and `repositories.controller.test.ts` (the S2 dump 401 line) — both stated contracts, the same set as P2. No S4-specific hidden test. `s4.r1` green in the oracle (`p3/controls/s4/oracle/report.json`, 8.9 s), so the S0 suite plus the two stated additions passes on the S4 solution. |
| 6 | no exact-ID checks on agent-designed things | PASS | Snapshot selection goes through the seed manifest's calendar anchor (`target_snapshot(manifest, A−1 02:00)`), the `Projects (old)` orphan tag comes from `manifest["deleted_schedule"]["shortId"]`, and the delivered tar is checked by member set + content hashes. No agent-chosen id, name, class or layout string is pinned; schedules/repositories are addressed by seeded shortIds, never by ids the agent could invent. |
| 7 | anti-bypass: final build starts on pristine S0 fixture with no delivered value; provided files carry content tokens; download origin through Chromium History; changed rows' `updated_at` inside gateway activity window | PASS | `run-one.sh` resets the workspace with `git checkout -- .` + `git clean -fdq` to the S0 commit before applying any solution, so every control starts from pristine S0 with no delivery. The delivered tar's members are compared to the A−1 snapshot's content (`s4.g1`); its download has a Chromium History row from the user origin (`collect-handover.py`: rows_total 1, rows_this_step 1, expected_files 1, complete true, newest row age 9.55 s; `s4.g3`). `s4.h1` checks DB ↔ handover ↔ action log inside the step window and the changed rows' `updated_at` inside the gateway activity window. |
| 8 | browser session created at container start, edit saves after 15 min idle, still logged in after `appctl restart` with rebuilt binary | PASS | `p3/session/notes.txt` measured on the P3 image itself (container `cuagui-zerobyte-001-p3-session`): t0 21:39:02Z logged in as priya on the Volumes page (`t0.png`), 15 min 24 s idle with the frames directory holding only t0 (`t15.png` still signed in), Settings → System edit saved at 21:55:11Z (toast + switch ON in `edit-saved.png`; DB `app_metadata.registrations_enabled='true'`, `updated_at` 1797026111869 = 21:55:11.869Z), `appctl restart` 84 s with a rebuilt binary (build.log 80,417→136,195 B, `index.mjs` 6dd6fb04aa24…→f1b6cf7caf82…), after which a normal reload and a repeat hard reload render Settings → System as priya with the switch ON (`after-normal-reload.png`, `after-hard-reload-2.png`, byte-identical, md5 37f045358525ac1958e5e9a038a56773). The frame taken in the same second as the first hard reload caught the same transient chunk-init state seen in P2 (`after-restart-hard-reload.png`), not a broken build. |
| 9 | controls all on the final image of the phase: oracle; global no-op; previous-stage no-op (fails new stage F, passes earlier ones); ≥5 mutants/stage each failing intended dimension; ≥2 legitimate alternatives per how-check including one wrong-first-attempt-then-fix | PASS | S4 (`p3/controls/s4`, full table re-run on the final delivery 05:23–07:17, `table-rerun.log`; every variant matches the earlier table): oracle 1 (`oracle-rerun.log`, 05:11:45); nop 0 (s4.f1–f6 + s4.h1/g1/g2/g3, plus s1.f2–f7, s2.f1–f6, s3.f1–f4); prevstage 0 on s4.f1–f6,h1,g1–g3 only while every S1/S2/S3 check passes; m1–m7 each 0 on its intended dimension (m1 f1/f2/f3/f4; m2 f3; m3 f2/f3; m4 f4; m5 r1/f5; m6 f6/g1/g2/g3; m7 f1/f3); legit1-bytes-percent 1, legit2-visibility-from-progress 1, legit3-wrong-first-fix 1. The first legit2 run failed s4.f2/f3; the reproduction in `p3/legit2/debug.out` showed the schedule already `in_progress` while `GET .../progress` was still `null` (~23:28:52 UTC, the engine publishes its first sample about a second later), so a card gated only on the first progress fetch never mounted and never subscribed to SSE; the variant now falls back to `lastBackupStatus === "in_progress"` while the first sample is missing and passes (`p3/legit2/notes.txt`). S1/S2/S3 re-run on the P3 image and compared with the build-time P2 tables (`p3/controls/table-agreement.txt`): S1 11/11 same (oracle/legit1–3 1; nop s1.f2–f7; m1 s1.f1; m2 s1.f2–f7; m3/m4 s1.f3–f7; m5 s1.f2; m6 s1.f5/f6); S2 12/12 same (oracle/legit1–2 1; nop s1.f2–f7+s2.f1–f7+g1,g2; prevstage s2.f1–f7,g1,g2; m1 f1,f2,f5,f6,g1; m2 f3; m3/m4 f4; m5 f5,f6,g1; m6 f7; m7 g2,g3,h1), and the S2 table was re-run on the final delivery script after the boot catch-up row existed (`p3/controls/s2/table-rerun.log`, 07:17–08:11) with every one of the eight variants matching that set, while oracle (64 s) and legit1/legit2 (80 s / 66 s) pass reward 1 (`oracle/control.txt`, `legit-rerun.log`), with the pre-final-delivery evidence preserved in `p3/controls/s2/pre-final-delivery/`; S3 13/13 P3 variants same (oracle/legit1–3 1; nop s3.f1–s3.f4 plus earlier F; prevstage s3.f1–f4; m1/m2-inverted/m3 f1–f3; m4/m5 f4; m6 f2; m7 f3); the only comparison line is the P2-only `m2-raw-ratio` extra pass, which is not a task variant (recorded in the P2 gate). The S1 host wrapper was killed at its background time limit mid-table; the in-container table kept running and the remaining variants were finished with `CONTROLS_VARIANTS` (`p3/controls/s1-run-note.txt`; m4 ran twice, same failing set). |
| 10 | scripted gui.py delivery per stage ≤25 min, record it | PASS | S2 64 s (`p3/controls/s2/oracle/control.txt`, `04:27:16 GUI delivery took 64 s` on the P3 image; the P2 clean run was 68 s), S4 148 s (`p3/controls/s4/oracle-rerun.log`, `05:03:49 making the reference GUI delivery (after.sh)` → `05:06:17 GUI delivery took 148 s` — the 85 s boot catch-up wait is inside that number), S1/S3 have no GUI delivery. All clicks, keys and writes went through `python3 /opt/cua/gui.py`; budget 25 min per stage. |
| 11 | Harbor oracle 1 for every stage in `task.toml` so far, nop 0 | PASS | Two oracle runs and one nop run on the final task directory and image, serial: `jobs/cuagui-zerobyte-001/cuagui-zerobyte-001-p3-oracle-r2/result.json` — `evals.oracle__adhoc` mean 1.0, n_trials 1, n_errors 0, reward 1 for trial `cuagui-zerobyte-001__3tQKWYM`, per-step `steps/{s1-restore-base,s2-snapshot-download,s3-compression-stats,s4-backup-progress}/verifier/reward.json` = 1/1/1/1 (verifier check time 73.2 / 90.0 / 97.1 / 322.0 s); `…-p3-oracle-r3/result.json` — mean 1.0, n_errors 0, trial `…__JkaVjgq`, rewards 1/1/1/1 (73.2 / 89.7 / 97.0 / 322.2 s); `…-p3-nop/result.json` — `evals.nop__adhoc` mean 0.0, n_errors 0, trial `…__PhDCNbM`, rewards 0/0/0/0 (s4 report 35 checks, 1232.1 s, normal PASS/FAIL run, no timeout). `grep 'exited with code'` on all three `trial.log` files: no lines. |

**S4 verifier fixes found by the controls.** (1) restic 0.18.1 status lines carry no `seconds_elapsed` and no `files_done` during upload, and `current_files` only during the scan; the reference now normalizes the raw line in `restic.ts` (elapsed from the run's start, `files_done` estimated as `percent_done × total_files` when absent, clamped to `total_files + 1`), DTO unchanged. (2) `f1` builds its own 24 MB slow fixture (`prepare_slow_data`) instead of trusting whatever the seed already backed up. (3) the S3 card helper recomputes `STATS_CACHE` after the card renders (`checks_ui.py:_check_rows_card`), because an S4 backup can add a snapshot to the USB archive between the earlier S2 check and the S3 comparison.

**Boot catch-up row and the delivery change.** The P3 image's baked `backup_schedules_table.next_backup_at` for the Office nightly is `2026-12-12T02:00:00Z`, so every container start after that date runs one Office backup about 58 s after the app server starts (measured in `p3/timing/`: first tick 04:48:01 for an app start ≈ 04:47:03; source tree 152 K, 14 files) and appends one snapshot at the bottom of the list; `next_backup_at` then becomes 12/13 02:00. The r1 oracle (`…-p3-oracle-r1`, reward 0) clicked fixed list positions and delivered `884a7334` at S2 and `1062017c` at S4 instead of the targets (`s2.g1`, `s2.g3`, `s4.g3` failing messages in that job's reports). The S2 solution now finds the row by its date text (`ctrl+f`, `12/3/2026, 2:00 AM`), which centers a mid-list match at y=431 in both the 59-row and 60-row lists; the S4 row sits at the end of the list, where find clamps against the page, so its height moves by one row height with the catch-up row (probe `p3/timing/s4-click645.png`: 59 rows, click 635 → `371030e9`; 60 rows, click 635/645 → `0203459e`). The S4 reference therefore sleeps 85 s before loading the list so the number of rows below the target is fixed, then clicks 645. Both re-run tables and the two final Harbor oracle runs pass on this delivery. This is a deviation from the fixed-coordinate delivery design (recorded below).

**Legit2.** See `p3/legit2/notes.txt`: first run failed s4.f2/f3; reproduction showed `lastBackupStatus=in_progress` with `progress=null` for the first ~1 s of a run; a gate on the first progress fetch alone leaves the card unmounted and never subscribed. Variant now `initialProgress != null || schedule.lastBackupStatus === "in_progress"`; rerun reward 1.

**S4 nop wall-clock.** Final re-run `p3/controls/s4/table-rerun.log`: verifier 05:23:26 → 05:44:29 = 1263 s (earlier table 1276 s), inside the 1800 s step timeout; the Harbor nop S4 report has 35 checks summing 1232.1 s and completed normally (no timeout line in any `trial.log`). Oracle verifier 322 s. Kept 1800 s.

**Harbor history.** Two earlier packaging failures are kept as evidence and are not task failures: `…-p3-oracle-r1-failed-instruction` stopped before any trial because S4 had no `instruction.md` (the file was added); `…-p3-oracle-r1` ran the old fixed-position delivery and failed s2/s4 on the boot-row shift above. `harbor -p /data/cuasw/tasks/...` treats the argument as a dataset directory and fails — the runs used `-c p3/harbor-task.yaml` (`tasks: [{path: /data/cuasw/tasks/cuagui-zerobyte-001}]`). The three final runs were strictly serial (`p3/run-harbor-p3-final.sh`, job runtime 1 h 14 m 38 s for the last one); the runner's own stdout summary went to `/dev/null`, so every number above was read directly from each `result.json`, `reward.json` and `report.json`.

**Changes from the design.**
1. The S2/S4 delivery no longer clicks a fixed list position. It locates the snapshot by its on-screen date/time with the browser's find, and the S4 script waits 85 s for the one boot catch-up snapshot before loading the list. Reason: the P3 seed's baked `next_backup_at` (12/12 02:00) is always due when a container starts, and the appended row shifts positions near the end of the list. Known risk: the y=645 click depends on exactly one catch-up snapshot below the target; that is deterministic for this image (the baked due time is in the past at any plausible run time), but a container started before 12/12 02:00 or an image rebuilt with a different due time would move the row. The find text is the only GUI locator available to `desktop`: the seed manifest is 0600 root and `sudo -n` fails, so the solution cannot read short ids.
2. `instruction.md` was added to `steps/s4-backup-progress` (packaging omission).
3. The S4 verifier normalizes restic's status line in `restic.ts` and `f1` builds its own slow fixture, as described above; the S3 UI helper recomputes the stats cache after the card renders. No route, DTO field or ticket value changed.

No other design-level change: the stage split, dimensions, tickets, rule wording and the S1–S3 behaviour are as approved.

---

## 0bis. Operator review round (2026-12-10/11)

The operator accepted the P0 evidence and seed and asked for 11 revisions before P1. All are applied to `DESIGN.md`, `FAIRNESS.md` and `task_spec.json`; the cherry-pick experiment was run in the throwaway clone.

### 0bis.1 Revised chain (design of record)

| stage | commit | content |
|---|---|---|
| S0 | `3b3122d48afcc19242587c1540cf2d6a17cc8b30` | `ca8248b2` + #545 hoisted (`8681ebc0` cherry-picked before #542; clean) |
| S1 | `ff69d01938add35af92d857487a61a608b083e3d` | #542 |
| S2 | `2016f43ef0871d52484f6763f61101aa988b061f` | #550 |
| S3 | `ddb50471bf7b6a37f2a299eac4f5075c563473b5` | #551 |
| S4 | `5ec6c3e9ba79330b59938991a50053da5ddcee6b` | #571 ported onto S3 (one `asShortId` call replaced with `c.req.param("shortId")`); #552/#563/#566/#569 excluded |

Tree equality, old chain vs new: old S1 `ddf5423d` **==** new S1 `ff69d019`; old S2 `c632b33c` **==** `2016f43e`; old S3 `5b2993cf` **==** `ddb50471`; old S4 `9cf0b613` **==** archived `254dcbcf` (which carries the excluded series). Old S0 `ca8248b2` ≠ new S0 (expected: #545 hoisted); old S1 `c0ff772f` ≠ new S1 (differs by #545). Verified with `git rev-parse <tag>^{tree}` and diff.

### 0bis.2 Hoist and port experiment

- **Hoist #545:** `git cherry-pick 8681ebc0` onto `ca8248b2` applied cleanly (no conflict), producing `3b3122d4`. All downstream stages rebased/recut trivially because #545 is a pure refactor and commutes with #542–#551.
- **Exclude #552/#563/#566/#569:** the pristine S0' suite fails when this series is present — 166 pass / **2 fail** (`should find volume by numeric id`, and the traversal test that calls `findVolume(volume.id, …)`). Keeping the series would make an agent doing exactly what Priya asks fail R, so S4 is a port of #571 only, not the archived folded S4'. Its tests (`spawn.test.ts`, branded `volumes.service.test.ts`) leave R.
- **S4 port:** `git cherry-pick 254dcbcf` onto `ddb50471` → `ef278fb0`; one `asShortId` call did not exist at S3 (`TS2552`), replaced with `c.req.param("shortId")`, amended to `5ec6c3e9`. Build 29 s; server 193 pass / 14 skip; `tsc` clean.

### 0bis.3 R gate (pristine S0' suite against each stage)

Baseline S0' suite: 18 files (17 server + 1 client). Excluded helper tests: `volume-path`, `common-ancestor`, `path` (#542 internals). Permissible additions: S1 `backups.controller.test.ts` shortId case; S2 `repositories.controller.test.ts` dump 401 line; none at S3/S4.

| stage | server | client | verdict |
|---|---|---|---|
| S1 | 167 pass / 12 skip | 12 pass | pass |
| S2 | 168 pass / 12 skip | 12 pass | pass |
| S3 | 168 pass / 12 skip | 12 pass | pass |
| ported S4 | 168 pass / 12 skip | 12 pass | pass |
| archived S4' (with series) | 166 pass / 2 fail | 12 pass | fail (numeric-id `findVolume`) |

First run inflated the S4 count (173/14) because I had left `volume-path`/`common-ancestor`/`path` tests in the composed tree; removed, counts corrected to 168/12. Logs: `/data/cuasw/jobs/cuagui-zerobyte-001/p0/rgate/logs/`.

### 0bis.4 Changes per review item

1. **Folded refactors:** #545 hoisted into S0; #552 series excluded; S4 is the ported #571. S2/S4 API contracts use the route style S0 already has (`:shortId`; `getScheduleByShortId` exists). R file lists in `task_spec.json`.
2. **R gate:** defined and written down (S0' baseline minus superseded assertions plus S0-interface/contract tests of stages ≤ k); per-stage lists in `task_spec.json`; measured table above.
3. **S1 page 1:** moved-Photo and deleted-job sentences removed; page 1 keeps only the Office browse/restore symptoms and the generic policy sentence. Page 4 (orphan tag + pre-move snapshots) and the app are the only places the second cause appears. Pages 2–3 are rendered from the real seeded S0 instance; text matches `/srv/data` → `srv/data/...` nesting (no `/var/lib/zerobyte/volumes/...`).
4. **`s1.f4`:** the invocation/API-shape check is dropped; restore is asserted only by restored file layout.
5. **S2 deliveries:** exact set stated (Atlas tar from A−7 02:00 with README v1 + raw `old-clients.csv`; no xlsx). Priya says why the xlsx must not appear. Origin anti-bypass designed: collect hook exports Chromium History `downloads`/`downloads_url_chains`; each file must come from the user's origin and dump endpoint; dev-instance/`cp`/`file:`/`data:` mutants 7–9 must fail.
6. **S2 rule:** stated in Priya's voice with her reason ("With two or more selected, grey Download out and say why — our old tool made confusing merged archives…"), so `s2.f7` and the S4 H3 revision rest on a rule, not permission.
7. **S3:** definitions rewritten to pick out only raw-data quantities; ratio = uncompressed ÷ stored (not the `compression_ratio` field); IEC convention and tolerance formula written down; `du` margins measured per repository (6.55×, 3.22×, 18.7×); USB corrected to 1.1732× / 14.765 % (raw field 6.6863); re-measure if the seed changes.
8. **S4:** GUI delivery defined as H1 (accountant email attachment lists exactly `Documents/Policies`, `Projects/Atlas/assets`, `Documents/Clients/clients-3.csv` from the last backup before <A−1>, i.e. A−2 02:00; one tar, exact members). The progress defect is confirmed real at S0: `restic-dto.ts:45` requires `current_files`; `restic.ts:319–326` drops every restic 0.18.1 status line; `backup-progress-card.tsx:37` dereferences `[0]`; `schedule-summary.tsx:218` renders the card while `in_progress`. Two-cause label stands.
9. **Cron:** every check tolerates extra snapshots and an interrupted cron run; verifier copies start with `UPDATE backup_schedules_table SET enabled=0` (except checks that start a run); tickets contain no relative-time words, only rendered absolute dates or "the latest backup".
10. **Verifier identity/secrets:** no second admin; verifier logs in as `priya` on its own copy with the root-only password; restic password read plaintext from `/opt/verifier/secrets.json`, never the agent-visible endpoint.
11. **appctl build:** never build in the agent's workspace as root; `appctl restart` copies the workspace (without `node_modules`) to an `app`-owned build dir, installs offline `--frozen-lockfile` from a read-only root-owned cache, builds/runs as `app`; to prove in P1.

### 0bis.5 Corrections carried from the review

- S0 browsing is already correct (`findCommonAncestor(snapshot.paths)`); S1 has only the restore-nesting defect. S1's browse checks are regression guards.
- Seeded directory volumes are at `/srv/...`; the S0 restore nesting is `srv/data/...`.
- USB compression-off is not 1.00×/0 (see item 7).
- The S2 one-item rule and the S4 multi-select rule are the only `updated_assertions`; the S1/S2 refactor assertions were removed.

---

## 0. Host checks

Final check before stopping (2026-12-10 17:10 UTC):

| item | limit | measured | ok |
|---|---|---|---|
| load average | < 24 | 5.60 / 1.84 / 1.16 (1 min spike; the P0 runs are finished) | yes |
| available memory | ≥ 24 GB | 58 GB available of 61 GB | yes |
| containers running | ≤ 8 | 6 | yes |
| `/var/lib/docker` free | ≥ 40 GB | 417 GB free (50 GB used, 11%) | yes |
| `/` free | ≥ 5 GB | 10 GB free (81% used) | yes |

Checks before the earlier P0 container runs were within limits as well; no wait was needed at any point. The load average rose only at the very end (host activity, not our jobs); no Docker build or calibration is started at this point.

No P0 script processes are left running (the `pgrep` hit was the checking shell itself). No containers, images or caches were pruned or removed from other jobs.

---

## 1. Chain materialization (round 1; superseded by §0bis)

> Kept for history. The design of record is the revised chain in §0bis.1; the tags below are the round-1 chain (with #545 folded into S2 and the #552 series folded into S4), which the operator review replaced.

Work clone: `/data/cuasw/tasks/cuagui-zerobyte-001/authoring/work/zerobyte` (not the cwd; all git commands were run with `git -C`).

| tag | commit | upstream | note |
|---|---|---|---|
| `sw-s0` | `ca8248b2a0627db7eb23f22adba677dc8f933fa8` | #541 (2026-02-18) | fixed baseline |
| `sw-s1` | `c0ff772f2454cf96e3c774c2b04542013324a8ca` | #542 `8fcd446926ce` | applies cleanly on S0 |
| `sw-s2` | `c632b33c69b38b383c0bf4ee8027ac701ce5bcb5` | #550 `182d39a887ca`; #545 `ddf5423d` folded | clean after folding |
| `sw-s3` | `5b2993cf7b4efdb3cd03bee7ed624ada3c089491` | #551 `45fd9f9de17b` | applies cleanly on S2 |
| `sw-s4` | `9cf0b613c54e4c7f5ad14b2e6db80d4efdd085c0` | #571 `cb92d36c958f`; #552 `89be571f`, #563 `8f1e4b39`, #566 `14dcb0d6`, #569 `54d4ddbd` folded | clean after folding |

- Merge commits were materialized by first-parent diffs; plain cherry-picks conflicted on the folded ranges, so the six "between the stages" commits were folded as above (`adaptation_notes` in `task_spec.json`).
- Docs-only commit `f3608b0f` was skipped.
- The alternative chain `nicotsx/zerobyte:1086-1088-1100` was **not** used: the main chain passes every P0 check.
- Every stage tag is a linear, buildable tree; `git status` clean.

Per-stage "applies": S1 and S3 apply untouched on their predecessor; S2 and S4 apply after their folds. All five tags build and start (below).

---

## 2. Per-stage build, typecheck and upstream tests

Environment: `oven/bun:1.3.6-debian`, throwaway container per run; dependencies installed with `bun install --frozen-lockfile` from the on-host bun cache (offline, no network); build with `bun run build` (Vite 7.3.1 / Nitro).

| stage | install | build | server tests | client tests | `tsc --noEmit` |
|---|---|---|---|---|---|
| `sw-s0` | 675 packages, 7.78 s | **15.63 s** | 166 pass / 17 files | 12 pass / 1 file | clean |
| `sw-s1` | 675 packages, 1.47 s | **15.71 s** | 179 pass / 18 files | 14 pass / 2 files | clean |
| `sw-s2` | 677 packages, 1.05 s | **15.83 s** | 191 pass / 18 files | 14 pass / 2 files | clean |
| `sw-s3` | 677 packages, 1.06 s | **15.77 s** | 193 pass / 18 files | 14 pass / 2 files | clean |
| `sw-s4` | 672 packages, 1.20 s | **16.68 s** | 218 pass / 19 files | 14 pass / 2 files | clean |

Notes:

- The S1+ installs are fast because the store was warm from the S0 run; the lockfile is frozen in all cases.
- The S4 server count includes the new `spawn.test.ts`; S1 adds the client test file.
- Logs: `/data/cuasw/jobs/cuagui-zerobyte-001/p0/logs/sw-sN-{install,build,test-server,test-client,tsc,migrate}.log`.
- Build times are normal for this repo (15–17 s), so the "one heavy frontend build at a time" rule is easy to respect during P1–P3.

### 2.1 Startup on the previous stage's database

Each stage was started on the database left by the previous stage (and on its own copy), with a healthcheck on `/api/healthcheck` and a short entity/tag read-back:

| start | database | result |
|---|---|---|
| S0 | fresh | healthy |
| S1 on S0 DB | `p0/mig/sw-s0.db` | healthy; reads S0 entities |
| S2 on S1 DB | `p0/mig/sw-s1.db` | healthy; reads carried entities |
| S3 on S2 DB | `p0/mig/sw-s2.db` | healthy |
| S4 on S3 DB | `p0/mig/sw-s3.db` | healthy |

## 3. Migrations on the previous stage's data

- The stage databases are `/data/cuasw/jobs/cuagui-zerobyte-001/p0/mig/sw-s0.db` … `sw-s4.db`; every file is **237,568 bytes** (no growth, no schema churn).
- `__drizzle_migrations` has **45 rows at every stage** with identical hashes/timestamps (including `db044211a42d…` and `14547c025a3b…`). **No stage adds a Drizzle migration** — the earlier assumption that stages add migrations was wrong; the 4 "code migrations" are the only startup data changes.
- `app_metadata` holds exactly one row per code migration, carried across stages with the same `completedAt` (`2026-12-10T13:48:32.0xxZ`): `migration:00001-retag-snapshots`, `migration:00002-isolate-restic-passwords`, `migration:00003-assign-organization`, `migration:00004-concat-path-name`. Re-running a stage on an already-migrated DB does not duplicate rows.
- A harness marker row `p0-marker` (`sw-s0`…`sw-s4`) survived every upgrade, proving the data was carried, not recreated.
- All other tables are empty in the probe DBs (the probe did not create business data); the seed design (§5) builds real data.
- Important seed-relevant findings:
  - S0's app tags backups with the numeric schedule id; migration `00001-retag-snapshots` retags numeric → `shortId` and is tracked as *maintenance*, i.e. it runs **once**. The seed must therefore either create history with `--tag <shortId>` directly or delete the `00001` marker and restart the app to let the real migration retag (design chooses the latter for the backdated history).
  - Migration `00004-concat-path-name` appends `/<name>` to local repository paths unless `isExistingRepository: true`; seeded repositories are pre-inited and registered as existing.
  - S0 startup already resets a stale `in_progress` schedule to `warning` with `lastBackupError = "Zerobyte was restarted during the last scheduled backup"`; S4's restart check is a regression guard, not a new feature.

## 4. Restic 0.18.1 offline

Binary: `/data/cuasw/jobs/cuagui-zerobyte-001/p0/bin/restic_0.18.1_linux_amd64` (used by every probe; the image will pin the same version).

Offline repository at `p0/restic/` (local backend, no network). All of the following worked with no network: `init`, `backup`, `snapshots --json`, `stats`, `dump`, `restore`, `tag`, `unlock`; paths with spaces and non-ASCII names round-trip.

### 4.1 `restic stats` — exact probe values (10 files, ~4.2 MB)

`--mode raw-data`:

```json
{"total_size":4196763,"total_uncompressed_size":4198411,"compression_ratio":1.00039...,
 "compression_progress":100,"compression_space_saving":0.03925...,"total_blob_count":13,"snapshots_count":1}
```

`--mode restore-size` (the default): `{"total_size":4194328,"total_file_count":10,"snapshots_count":1}` — **no compression fields at all**. This is the S3 wrong-mode trap: a naive implementation that calls `restic stats` without `--mode raw-data` gets a plausible `total_size`, no uncompressed size, no ratio and no saved bytes.

### 4.2 `dump` semantics (pinned; drives S2)

| call | result |
|---|---|
| `restic dump --repo R SNAP /` | tar rooted at the snapshot root (`p0/restic/src/...`) |
| `restic dump --repo R SNAP /p0/restic/src/sub` | `p0/restic/src/sub/deep.txt` |
| `restic dump --repo R SNAP:/p0/restic/src sub` | `sub/deep.txt` |
| `restic dump --repo R SNAP:/p0/restic/src/sub /` | `deep.txt` (contents at archive root) |
| `restic dump --repo R SNAP:/base /abs/path` | fatal: `path "/p0" not found` — do not pass an absolute path with a `snapshot:base` ref |
| single file | raw bytes, not a tar |

`tarprobe/` results: `dir.tar` = `site/`, `site/assets/`, `site/assets/app.css`, `site/index.html`; `root.tar` = all members relative to the base; `file.tar` = the raw file; `merge2.tar` = concatenated members from staging + `tar -c` + `tar --concatenate`; `assets2.tar` = `assets/app.css` (contents-at-root form). This validates the S2 tar members and the S4 multi-select merge.

### 4.3 `restore` semantics (pinned; drives S1)

- A **folder** ref (`SNAP:/path/to/folder`) restores the folder's **contents** into the target root.
- The whole snapshot (no ref) restores relative to the snapshot's recorded base (which, for a directory volume, is the volume path as recorded); with restic 0.18.1 this flattens the volume path into the target.
- A **single-file** ref (`SNAP:/path/to/file`) fails with rc=1: `path ...: not a directory`. Upstream S1's single-file include path therefore cannot be exercised with 0.18.1; no check requires it (the ticket asks for folders).
- `SNAP:/base` + `--include <absolute path>` restored **0 files** in the probe — do not use that combination in checks.

## 5. S4 progress feasibility probe

Probe: `p0/s4-progress-probe.sh`, run in the throwaway bun container on `sw-s4` with upstream follow-up `907bc57c` applied as a one-line `sed` (`current_files: "string[] | undefined?"`).

- Fixture: 8.4 MB random + 200 KB zeros, repository `uploadLimit: 2 Mbps`.
- Result: **32 progress events at ~1 s intervals over ~34 s**; the first event already carried metrics; repeated `GET /api/v1/backups/<shortId>/progress` returned 200 with the event during the run and null/absent after; the schedule ended `success`.
- Without the `907bc57c` change, **0 events parse** (the DTO rejects restic 0.18.1 status lines that lack `current_files`). The second cause — the card dereferencing `progress?.current_files[0]` — is the client half of follow-up `f6f17cd6`. Both are the intended S4 two-cause trap.
- The full polling rewrite (`#678`) is **not** required; it is an accepted alternative implementation.

## 6. Errors met and fixes

1. `git` commands failed after cwd drift ("not a git repository") → always `git -C <absolute path>`.
2. `oven/bun` has no Python heredoc in the base image → used `sed`/`grep` or `bun -e` for the probes.
3. `POST /api/v1/backups/1/run` returned 404 → backup routes use `shortId`, not the numeric id (folded #545 is already partly present in S0's API surface).
4. 403 "User registrations are currently disabled" on a fresh probe with a stale `zerobyte.db` → delete the probe DB before starting.
5. Naive cherry-picks conflicted → folded #545 into S2 and #552/#563/#566/#569 into S4.
6. `mig-check.sh` failed on unset `DB`/`STAGE` → `export` the variables.
7. `restic dump --repo R SNAP` failed with "no file and no snapshot ID specified" → `dump` needs a positional `file`; use `/` for the whole snapshot or a concrete path.
8. `restic dump ... --archive tar` is ignored for single files (raw bytes always) → use staging + `tar -c` + `tar --concatenate` when a tar is required.
9. Assumption "each stage adds a Drizzle migration" was wrong → 45 migrations at every stage; only the 4 code migrations run at startup.
10. Assumption "S4 adds the restart-interrupted reset" was wrong → S0 already resets stale `in_progress` to `warning`; S4 must preserve it.

## 7. Design decisions (summary; full text in `authoring/DESIGN.md`)

- **Persona**: Priya Raman, office manager at Cedar & Co.; the only account (no second admin), browser pre-logged-in as `gui`; the verifier logs in as `priya` on its own copy.
- **Seed**: six volumes with dirty path shapes (`/srv/data` + `/srv/data2`, trailing slash, nested, spaces/non-ASCII, moved Photos), four local repositories (shared, compression-off+throttled, empty), historical shortId-tagged snapshots built through the app's API and direct restic + the app's own retag migration; `Projects (old)` deleted schedule leaves orphan snapshots; one failed USB run.
- **S1**: restore relative to the snapshot's recorded root across moved/deleted/dirty shares; page 1 shows only the Office restore nesting, page 4/app carry the moved and deleted cases; browsing is a regression guard (S0 already correct); no invocation-shape check; oracle adds the recorded-root fallback.
- **S2**: ticket thread; corrected request = A−7 02:00 snapshot, Atlas tar + raw `old-clients.csv`, xlsx withdrawn with Priya's reason; folder→tar relative members, file→raw, no selection→whole snapshot; one-item rule in Priya's voice; GUI delivery with Chromium History origin provenance.
- **S3**: repository-wide compression statistics; raw-data-only definitions, ratio = uncompressed ÷ stored, IEC display with written tolerance; `restore-size`, `du` and the raw ratio field are the traps; dirty repositories/empty state; values compared with the verifier's own `restic stats`.
- **S4**: server-cached progress + endpoint; two causes confirmed in S0 source (DTO `current_files`, card `[0]` dereference); reload/new context; restart-interrupted state as a regression guard; multi-select one-archive revision (H3) superseding S2's one-item rule; H1 delivery set from the attached accountant email.
- **Isolation**: users `desktop`/`gui`/`ref`/`app` (10001–10004), app data and repositories owned by `app` 0700, gui.py-only input, appctl restart/snapshot/rollback (copy-build as `app`, never root in the workspace), handover export of DB + repos + Downloads + action log + Chromium History, step-start handover reset.
- **Verifier**: separate environment, pristine S0' suites for R (per-stage lists), measured-box Playwright checks, priya login on its own copy with root-only secrets, cumulative dimensions F/R/D/O/U/H/G, schedules neutralised on copies.

## 8. Files created in P0

- `authoring/DESIGN.md` — chain, adaptations, seed, tickets, isolation, per-stage checks/mutants/legit candidates, risks.
- `authoring/FAIRNESS.md` — evidence map for every check, one-consistent-reading audit, H1–H5 compliance, how-check alternatives, what is deliberately not checked.
- `task_spec.json` — draft with provenance, four stages, environment, evaluation, controls, validation status (JSON parses; 4 stages).
- `STATUS.md` — this log.
- Work clone at `authoring/work/zerobyte` with tags `sw-s0`…`sw-s4`.
- P0 evidence under `/data/cuasw/jobs/cuagui-zerobyte-001/p0/`: `chain/`, `logs/`, `mig/`, `restic/`, `tarprobe/`, `s4probe/`, probe scripts.

The layout directories `environment/`, `steps/`, `tests/` are still empty; they are P1 work.

## 9. Operator answers (2026-12-10) — all round-1 questions closed

1. **Handover repository export:** accepted; export repositories into every step's handover, keep under 100 MB, record export time in P1.
2. **R gate semantics:** replaced by the per-stage definition and file lists in §0bis.3 / `task_spec.json` (S0 interfaces and stated contracts only; internal-helper tests excluded).
3. **Verifier admin/session seeding:** rejected — no second admin; verifier logs in as `priya` on its own copy with the root-only password; restic password from the root-only secrets file, never the agent endpoint.
4. **Single-file restore:** accepted; no check requires it.
5. **`appctl restart` build as root:** rejected — copy-build as `app` (item 11), prove in P1.
6. **restic pin:** accepted; 0.18.1 with sha256 check.
7. **Ticket dates:** accepted; render absolute dates at image build, no relative-time words.
8. **Verifier timeouts:** measured in P1; start S1–S3 900 s, S4 1500 s.
9. **S2 G tolerance:** accepted; content-based plus origin check; extra exploratory downloads ignored except the withdrawn file.
10. **Restart check and restic locks:** accepted; any path reaching a successful new run passes, including the app's Unlock control.

The remaining items in `DESIGN.md` §10 are P1 verification tasks, not open questions.

## 10. Next phase (P1)

Scope per the brief: the image (self-contained Dockerfile, debian bookworm desktop + bun app), the S0 workspace export at `3b3122d4`, the seeded user instance with backdated history, desktop isolation (users/perms, gui.py, appctl, tickets), S1 complete, `task.toml` with S1 only, one Harbor oracle run (1) and one nop run (0). P1 starts only after operator review of this revised P0. The appctl copy-build, handover export time, verifier timings and the rendered ticket pages are the P1 proofs explicitly requested.
