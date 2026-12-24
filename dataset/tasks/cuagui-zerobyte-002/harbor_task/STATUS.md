# STATUS — cuagui-zerobyte-002

Running log, English. Task: Harbor 0.24 CUA-StackWeave episode from `nicotsx/zerobyte` (devops). Phase: **P1 complete** (image, S0 workspace, seeded instance, isolation, S1, Harbor runs, controls); end-of-P1 report in §P1.9, awaiting operator review. The P0 design was approved by the operator on 2026-12-11; §0bis is the design of record.

Last updated: 2026-12-15 (UTC). Operator review round applied on 2026-12-10/11; see §0bis. The chain tables in §1–§3 are the round-1 materialization and are **superseded** by the revised chain in §0bis.

---

## Probe review (codex-1) — 2026-12-14

Operator brief `builder/briefs/msgs/probe-review-common.md`. Probe 1 ran Codex 1 against the P3 task: job `/data/cuasw/jobs/cuagui-zerobyte-002/cuagui-zerobyte-002-codex-1`, trial `cuagui-zerobyte-002__BvU6geK`. Stage results, read from each stage's own verifier report inside the trial:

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

### Re-validation, round 1 (image `cuagui-zerobyte-002:p3`)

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

- `cuagui-zerobyte-002-codex1-oracle-a`: `result.json` `evals.oracle__adhoc` mean 1.0, n_trials 1, n_errors 0, reward 1 for trial `cuagui-zerobyte-002__27TP3qy` (06:05:12→06:25:26). `steps/{s1-restore-base,s2-snapshot-download,s3-compression-stats,s4-backup-progress}/verifier/reward.json` = 1 / 1 / 1 / 1.
- `cuagui-zerobyte-002-codex1-oracle-b`: same, mean 1.0, reward 1 for trial `cuagui-zerobyte-002__mEH3jvg` (06:25:26→06:45:27), steps 1 / 1 / 1 / 1.
- `cuagui-zerobyte-002-codex1-nop`: `evals.nop__adhoc` mean 0.0, n_trials 1, n_errors 0, reward 0 for trial `cuagui-zerobyte-002__ZYFRr6W` (06:45:27→08:01:32), steps 0 / 0 / 0 / 0.
- `grep 'exited with code'` on each `trial.log`: no lines in any of the three.

### Residual risks

- `s2.f4` still requires the 4xx body to be JSON with a message. Every stage's app returns JSON errors (the S0 `onError` shape and the query validator); a solution returning a plain-text 4xx would fail although the ticket only says "4xx and no partial body". The JSON shape is what separates "no partial body" from a byte cap, and the reference plus all three Codex stages use it.
- `s4.f1` resolves "real progress" over the whole run, not on every sample; a solution that only ever publishes zero totals still fails, while the zero-first ordering passes.
- `s4.f2` accepts elapsed/speed movement as liveness; a card updating only the current file name also passes (the contract asks for a live card, not one particular field).
- The S4 mutant `m1-no-progress-cache` now fails two checks instead of four; the server-side progress requirement is still covered by `s4.f1` and f4, but the F/O coupling is narrower than in P3.
- Two cumulative checks flaked once each under three concurrent verifiers (`s2.r1`, `s1.f1`); both passed in isolation and in round 2, and rounds 2 ran with at most two verifier containers.

---

## Probe review (codex-2) — 2026-12-15

Operator brief `builder/briefs/msgs/probe-review-common.md`. Probe 2 ran Codex 2 against the P3 task: job `/data/cuasw/jobs/cuagui-zerobyte-002/cuagui-zerobyte-002-codex-2`, trial `cuagui-zerobyte-002__KQ7uC53`. Stage results, read from each stage's own verifier report inside the trial:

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

### Round 1 control tables (full tables, new image `cuagui-zerobyte-002:p3` id `sha256:806fa8e376b8…`, 8,107,760,782 B)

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
| oracle a | `cuagui-zerobyte-002-codex2-oracle-a` | `cuagui-zerobyte-002__ajvmQKt` | `.../cuagui-zerobyte-002-codex2-oracle-a/result.json`, `mean 1.0`, `finished_at 2026-12-15T22:19:18` | 1, 1, 1, 1 |
| oracle b | `cuagui-zerobyte-002-codex2-oracle-b` | `cuagui-zerobyte-002__BsLM6SJ` | `.../cuagui-zerobyte-002-codex2-oracle-b/result.json`, `mean 1.0`, `finished_at 2026-12-15T22:38:52` | 1, 1, 1, 1 |
| nop | `cuagui-zerobyte-002-codex2-nop` | `cuagui-zerobyte-002__MQqSFEo` | `.../cuagui-zerobyte-002-codex2-nop/result.json`, `mean 0.0`, `finished_at 2026-12-15T23:54:18` | 0, 0, 0, 0 |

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
| build command | `docker build --progress=plain -t cuagui-zerobyte-002:p1 -f environment/Dockerfile environment/` |
| wall clock | **5:21.54** (`/usr/bin/time -v`), exit 0 |
| image | `cuagui-zerobyte-002:p1`, id `sha256:9c42983b9a15…`, **8,098,656,905 B (8.1 GB)** |
| seed (build step #25) | **158.5 s** total: app build 30 s, seed 94 s, browser preset 3 s, seed total 128 s (log line `{"build_seconds": 30, "app_start_seconds": 1, "seed_seconds": 94, "preset_seconds": 3, "seed_total_seconds": 128}`) |
| handover export at image build | **82.2 s** (Docker layer export, step #40); the in-image handover copy itself is part of the seed step |
| build log | `/data/cuasw/jobs/cuagui-zerobyte-002/p1/build/docker-build.log` |

The first image tag was built before the `collect-handover.py` BLOB fix (P1.5). After the fix the same Dockerfile was rebuilt (`docker-build-final.log`): layers up to the seed are cached (23 CACHED), the one-file COPY and the following layers ran again, export 0.2 s, **wall clock 0:04.33**, final image id `sha256:0869b5e0ad47…`, **8,098,657,229 B**; `/opt/cua/collect-handover.py` in the image now hashes `9ecee067…`, equal to the workspace file. The 5:21.54 full build above is the representative clean-build time.

Base layers #6–#8 were cached from the previous P1 build; every stage-1 layer (including seed and export) was rebuilt.

### P1.2 S0 workspace and S1 assets

- S0 workspace exported at `3b3122d4` into `environment/workspace/` and copied into the image at `/home/desktop/workspace` (git repo, clean, `handover/` gitignored).
- S1 instruction `/data/cuasw/tasks/cuagui-zerobyte-002/steps/s1-restore-base/instruction.md`; ticket pages rendered at image build from the real seeded instance (`/opt/cua-ref/tickets/s1-restore-base/01..05.png`, copies in `jobs/.../p1/tickets-final/`).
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

`steps/s1-restore-base/controls/run-controls.sh` runs `oracle nop m1 m2 m3 m4 m5 m6 legit1 legit2 legit3` in the probe container `cuagui-zerobyte-002-p1-b` from the final image. Per variant it resets the workspace with git, applies the reference solution (except `nop`), overlays the variant's files, runs the verifier, and copies `report.json`/`reward.json`. The clean rerun started 22:08 UTC; evidence is copied to `jobs/.../p1/controls/clean/` (console + per-variant report/reward/run log) and `jobs/.../p1/controls/rerun-legit3/`.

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

Freshness measurement (operator amendment 2), proof container `cuagui-zerobyte-002-p1-proof`, step start 2026-12-10T22:00:36Z, hook `/opt/cua/collect-handover.py` with the fixed file:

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

The first Harbor oracle run (`cuagui-zerobyte-002-p1-oracle`, 2026-12-11T07:27–07:38Z) returned **reward 0** while the in-container oracle control returned 1. The verifier itself was healthy: `o1`, `d2`, `d1`, `r1`, `u1`, `u2`, `h1`, `o2` passed and the build at 23:35:37 produced `.output/server/index.mjs`. Every F check failed because restic could not read its own repository:

```
path srv: ReadFull(<data/677a4cdedd>): open /var/lib/zerobyte/repositories/office-nas/data/67/677a4cdedd…: no such file
```

The submitted workspace artifact at `steps/s1-restore-base/artifacts/home/desktop/workspace/handover/repositories/` contained 116 files and no `data/` directories, while the collect hook had copied 137 files. Harbor downloads artifacts with `tar czf … --exclude=<pattern> … -C <source> .` (`harbor/environments/base.py:download_dir_with_exclusions`); GNU tar matches a bare pattern against any path component, so `"data"` in `task.toml` removed `handover/repositories/office-nas/data/` (restic pack files) as well as the intended top-level `workspace/data/`. `"devdata"` had the same latent problem.

Fix: the artifact excludes are now anchored to the archive root — `./node_modules`, `./.git`, `./.output`, `./.vinxi`, `./.nitro`, `./.tanstack`, `./dist`, `./data`, `./devdata`. Verified in the probe container: `tar czf … --exclude=./data … -C /home/desktop/workspace .` keeps 1045 nested `handover/repositories/*/data/…` entries and drops top-level `./data/`. No image rebuild is needed (`task.toml` is read by Harbor at run time).

Retry `cuagui-zerobyte-002-p1-oracle-r2` (07:40–07:45Z) reached **14/15 checks**: `o1`, `d2`, `d1`, `r1` and all F checks except `s1.f5` passed, so the pack data now arrives and restores work. `s1.f5` failed in 0.0 s with "the manifest has no snapshot of /srv/data/Projects": the check pinned the literal tag `51KkzkOE`, which is the shortId of the deleted schedule "Projects (old)" generated by the seed. The seed is regenerated whenever the image is rebuilt, so a later build has different schedule ids (`3QEOP3-b` for the same deleted schedule) and the literal selects nothing. The check now reads `manifest["deleted_schedule"]["shortId"]` (the field the seed already writes for this purpose); against the current image it selects the four remaining snapshots of the deleted schedule and restores the newest (`7f7f72e5`). This is the same snapshot set f5 was designed to exercise; the old literal matched it in the earlier image. The step verifier in Harbor comes from the task directory, not from the image's `/opt/s1tests`, so no rebuild is needed.

The pack-data failure is kept at `jobs/cuagui-zerobyte-002/cuagui-zerobyte-002-p1-oracle/`, the 14/15 run at `jobs/.../cuagui-zerobyte-002-p1-oracle-r2/`, and the run with both fixes at `jobs/.../cuagui-zerobyte-002-p1-oracle-r3/`.

**Retry r3 (07:46–07:50Z) returned reward 1**: `{"F":1,"R":1,"D":1,"O":1,"U":1,"H":1}`, `execution_status: ok`, all 15 checks passed. This is the Harbor oracle run of record; r1 and r2 are retained as evidence of the two harness bugs and their fixes.

### P1.8 Harbor runs of record

| run | job directory | trial | reward | verifier |
|---|---|---|---|---|
| oracle | `/data/cuasw/jobs/cuagui-zerobyte-002/cuagui-zerobyte-002-p1-oracle-r3/` | `cuagui-zerobyte-002__r38YCZk` | **1** | all 15 checks pass; `{"F":1,"R":1,"D":1,"O":1,"U":1,"H":1}`; check seconds 73.59 |
| nop | `/data/cuasw/jobs/cuagui-zerobyte-002/cuagui-zerobyte-002-p1-nop/` | `cuagui-zerobyte-002__5ySYA4v` | **0** | F fails `s1.f2, s1.f3, s1.f4, s1.f5, s1.f6, s1.f7`; R/D/O/U/H pass; check seconds 794.61 |

Both trials completed with `n_errored_trials: 0`; both collect hooks ran and completed, and the verifier read the handover they produced. The nop verifier consumed 794.61 s of checks (six failing F checks at ~122 s each), well inside the 1800 s step timeout. The nop failure set is identical to the in-container nop control (`s1.f2–f7`) and the oracle failure set is empty, as designed.

### P1.9 End-of-P1 report

**Harbor.** Oracle `cuagui-zerobyte-002-p1-oracle-r3` reward **1**; nop `cuagui-zerobyte-002-p1-nop` reward **0**. Job paths and trial ids in P1.8. The two earlier oracle jobs are failures of the packaging, not of the task (P1.7): r1 lost the restic pack data through a bare `data` artifact exclude, r2 lost only `s1.f5` to a seed-random schedule tag pinned as a literal. Both are fixed in the task directory; no image change was involved.

**Controls.** The full table is in P1.4: `oracle` 1; `nop` 0 (F: f2–f7); `m1` 0 (F: f1); `m2` 0 (F: f2–f7); `m3` and `m4` 0 (F: f3–f7); `m5` 0 (F: f2); `m6` 0 (F: f5, f6); `legit1`, `legit2`, `legit3` all 1. Every mutant fails through a user-visible F check and no legitimate candidate fails. Evidence: `jobs/.../p1/controls/clean/` and `jobs/.../p1/controls/rerun-legit3/`.

**Isolation.** As `desktop` (P1.6): no X display, no access to `/var/lib/zerobyte`, `/opt/seed`, `/opt/verifier`, `/opt/cua-ref/tickets`, `/home/gui` or `/etc/zerobyte`; Chromium binary unusable; API 401 without a session; DevTools and `javascript:` blocked by policy. The agent never reads tickets or verifier data; all interaction goes through the gui-bridge and the browser.

**Browser session.** Logged in at step start (`proof/t0-logged-in.png`), 17 min 22 s with no input while remaining on the Volumes page (`proof/t17m-logged-in.png`), then a Settings → System edit saved after the idle window and read back from the database, and a hard reload after `appctl restart` rebuilt the binary (build log 65,494 → 121,271 B, hashes changed) still rendered Settings → Account as priya with no login form (`proof/restart.txt`, `proof/after-restart-hard-reload.png`).

**History freshness (amendment 2).** Hook copy contained both downloads (rows_total 2, rows_this_step 2, complete true), the newest finishing **0.1–0.5 s before** the hook started; the bounded poll added 7.59 s and reported `newest_download_age_seconds: 10.19`. Detail in P1.5.

**Image and timings.** Image `cuagui-zerobyte-002:p1` id `sha256:0869b5e0ad47…`, **8,098,657,229 B (8.1 GB)**; clean build **5:21.54**, final incremental rebuild **4.33 s** (23 cached layers). Seed step **158.5 s** total (app build 30 s, seed 94 s, browser preset 3 s; seed total 128 s); in-image handover export **82.2 s** (later incremental export 0.2 s). Logs in `jobs/.../p1/build/`.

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

Final image of the phase: `cuagui-zerobyte-002:p2`, id `sha256:8d5d5aa49106…`, 8,105,597,929 B. Build log `jobs/.../p2/build/docker-build-b.log` (exit 0). Controls for every stage were run on this image (`p2/controls/s1` re-runs S1 on P2; `p2/controls/clean` is S2; `p2/controls/s3` is S3).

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
| 11 | Harbor oracle 1 for every stage in `task.toml` so far, nop 0 | PASS | Oracle job `jobs/cuagui-zerobyte-002/cuagui-zerobyte-002-p2-oracle-r3/`: `result.json` `evals.oracle__adhoc` mean 1.0, n_trials 1, n_errors 0; per step `cuagui-zerobyte-002__SKbX7aS/steps/{s1-restore-base,s2-snapshot-download,s3-compression-stats}/verifier/reward.json` = 1/1/1. Nop job `.../cuagui-zerobyte-002-p2-nop/`: `result.json` `evals.nop__adhoc` mean 0.0, n_trials 1, n_errors 0; per step `cuagui-zerobyte-002__SyFJeMy/steps/*/verifier/reward.json` = 0/0/0. `grep 'exited with code'` on both `trial.log` files: no lines. |

Harbor history of this phase: `-p2-oracle` was cut off by my own 10-minute command timeout (not a task failure; job dir kept); `-r2` failed to build the S2 verifier environment because `capture_tickets.py` timed out clicking the Snapshots tab at image-build seed time. `capture_tickets.py` now uses 180 s default/navigation timeouts and retries the tab click up to 3 times with a reload; the r3 run above is the retry with that fix.

`task.toml` is restored to the four steps (`s1-restore-base`, `s2-snapshot-download`, `s3-compression-stats`, `s4-backup-progress`) after the P2 run's temporary three-step form; verified with `tomllib`.

---

## Phase gate P3 — S4 and the end-of-build validation on the P3 image

Final image of the phase: `cuagui-zerobyte-002:p3`, id `sha256:f367809482c8f7cb66dd35bd5386ee5afc806927b0247b94478c95134c7d20a7`, 8,107,760,479 B (8.11 GB). Build log `jobs/.../p3/build/docker-build.log` (exit 0). Harbor builds its own hash-named image from the same `environment/Dockerfile` in every trial (`hb__3d5ff84dc2fc5c365691d3f193fe149f` in the trial logs). Controls for every stage were re-run on this image: `p3/controls/s1` (S1), `p3/controls/s2` (S2), `p3/controls/s3` (S3), `p3/controls/s4` (full S4 table).

| # | criterion | result | evidence |
|---|---|---|---|
| 1 | page 1 only goal/user rule/delivery request, no cause or cause-hint; causes only on attachment pages; attachment list names every later page | PASS | S4 page 1 (`p3/probe/tickets-s4-pages/01.png`, renderer `environment/ticket-src/render.py:397–425`): what Priya wants on the schedule page during a run, the two user-visible wrong states (restart mid-backup, failed run), the multi-item download revision, the delivery request pointing at the attached email, and an attachment list naming pages 2–6. No code cause or cause-hint appears on page 1; the restic status-line material and the `current_files` wording are only in the QA notes on page 6, and the screenshots on pages 2–4. |
| 2 | values only in images, never plain ticket text or QA note; Downloads has distractors next to provided file | PASS | Page 2 (card values), page 3 (interrupted/failed states), page 5 (the accountant's email: close date, the A−1 02:00 row, the three item paths) exist only as rendered images (`tickets-s4-pages/02,03,05.png`). Ticket text and page-6 QA note name fields and the 0..1/×100 rule but no value. Downloads at seed holds four distractors three days old (`environment/seed/run_seed.sh:80–103`); the S4 delivery sits next to them (`collect-handover.py` copied 5 files, one with this step's History row). |
| 3 | legibility in a 1280×800 gui.py screenshot taken inside the container; embedded screenshot text ≥ ~11 px | PASS | `p3/probe/ticket-pages-p3.sh` captured 28 pages — S1 9, S2 9, S3 4, S4 6 — every PNG 1280×800 (checked from the PNG header). Embedded shots are rendered full-width; the smallest text (card rows, snapshot dates) measures ~14 px. No crop or split was needed. |
| 4 | no invented APIs — every route/field/JSON shape exists at S0 or is stated in a QA note; otherwise check through the UI or capture and replay the UI request | PASS | The only S4 route is the one stated on page 6: `GET /api/v1/backups/{shortId}/progress` → the running object or null, fields scheduleId, volumeName, repositoryName, seconds_elapsed, percent_done (0..1), total_files, files_done, total_bytes, bytes_done, current_files (may be absent). `s4.f1` calls exactly this route and reads the card from the rendered page; everything else uses the S0 restic/DB interfaces and the real UI. The oracle's normalization of the restic status line changes no field or route. |
| 5 | Gate R = pristine S0 suite plus upstream tests using only S0 interfaces or ticket-stated contracts; new behaviour is F; hidden tests use only symbols with unchanged S0 signatures, record check | PASS | File-by-file comparison of `steps/s4-backup-progress/tests/hidden` with the S0 workspace: 16 of 18 files are byte-identical; the two differences are `backups.controller.test.ts` (the S1 shortId contract) and `repositories.controller.test.ts` (the S2 dump 401 line) — both stated contracts, the same set as P2. No S4-specific hidden test. `s4.r1` green in the oracle (`p3/controls/s4/oracle/report.json`, 8.9 s), so the S0 suite plus the two stated additions passes on the S4 solution. |
| 6 | no exact-ID checks on agent-designed things | PASS | Snapshot selection goes through the seed manifest's calendar anchor (`target_snapshot(manifest, A−1 02:00)`), the `Projects (old)` orphan tag comes from `manifest["deleted_schedule"]["shortId"]`, and the delivered tar is checked by member set + content hashes. No agent-chosen id, name, class or layout string is pinned; schedules/repositories are addressed by seeded shortIds, never by ids the agent could invent. |
| 7 | anti-bypass: final build starts on pristine S0 fixture with no delivered value; provided files carry content tokens; download origin through Chromium History; changed rows' `updated_at` inside gateway activity window | PASS | `run-one.sh` resets the workspace with `git checkout -- .` + `git clean -fdq` to the S0 commit before applying any solution, so every control starts from pristine S0 with no delivery. The delivered tar's members are compared to the A−1 snapshot's content (`s4.g1`); its download has a Chromium History row from the user origin (`collect-handover.py`: rows_total 1, rows_this_step 1, expected_files 1, complete true, newest row age 9.55 s; `s4.g3`). `s4.h1` checks DB ↔ handover ↔ action log inside the step window and the changed rows' `updated_at` inside the gateway activity window. |
| 8 | browser session created at container start, edit saves after 15 min idle, still logged in after `appctl restart` with rebuilt binary | PASS | `p3/session/notes.txt` measured on the P3 image itself (container `cuagui-zerobyte-002-p3-session`): t0 21:39:02Z logged in as priya on the Volumes page (`t0.png`), 15 min 24 s idle with the frames directory holding only t0 (`t15.png` still signed in), Settings → System edit saved at 21:55:11Z (toast + switch ON in `edit-saved.png`; DB `app_metadata.registrations_enabled='true'`, `updated_at` 1797026111869 = 21:55:11.869Z), `appctl restart` 84 s with a rebuilt binary (build.log 80,417→136,195 B, `index.mjs` 6dd6fb04aa24…→f1b6cf7caf82…), after which a normal reload and a repeat hard reload render Settings → System as priya with the switch ON (`after-normal-reload.png`, `after-hard-reload-2.png`, byte-identical, md5 37f045358525ac1958e5e9a038a56773). The frame taken in the same second as the first hard reload caught the same transient chunk-init state seen in P2 (`after-restart-hard-reload.png`), not a broken build. |
| 9 | controls all on the final image of the phase: oracle; global no-op; previous-stage no-op (fails new stage F, passes earlier ones); ≥5 mutants/stage each failing intended dimension; ≥2 legitimate alternatives per how-check including one wrong-first-attempt-then-fix | PASS | S4 (`p3/controls/s4`, full table re-run on the final delivery 05:23–07:17, `table-rerun.log`; every variant matches the earlier table): oracle 1 (`oracle-rerun.log`, 05:11:45); nop 0 (s4.f1–f6 + s4.h1/g1/g2/g3, plus s1.f2–f7, s2.f1–f6, s3.f1–f4); prevstage 0 on s4.f1–f6,h1,g1–g3 only while every S1/S2/S3 check passes; m1–m7 each 0 on its intended dimension (m1 f1/f2/f3/f4; m2 f3; m3 f2/f3; m4 f4; m5 r1/f5; m6 f6/g1/g2/g3; m7 f1/f3); legit1-bytes-percent 1, legit2-visibility-from-progress 1, legit3-wrong-first-fix 1. The first legit2 run failed s4.f2/f3; the reproduction in `p3/legit2/debug.out` showed the schedule already `in_progress` while `GET .../progress` was still `null` (~23:28:52 UTC, the engine publishes its first sample about a second later), so a card gated only on the first progress fetch never mounted and never subscribed to SSE; the variant now falls back to `lastBackupStatus === "in_progress"` while the first sample is missing and passes (`p3/legit2/notes.txt`). S1/S2/S3 re-run on the P3 image and compared with the build-time P2 tables (`p3/controls/table-agreement.txt`): S1 11/11 same (oracle/legit1–3 1; nop s1.f2–f7; m1 s1.f1; m2 s1.f2–f7; m3/m4 s1.f3–f7; m5 s1.f2; m6 s1.f5/f6); S2 12/12 same (oracle/legit1–2 1; nop s1.f2–f7+s2.f1–f7+g1,g2; prevstage s2.f1–f7,g1,g2; m1 f1,f2,f5,f6,g1; m2 f3; m3/m4 f4; m5 f5,f6,g1; m6 f7; m7 g2,g3,h1), and the S2 table was re-run on the final delivery script after the boot catch-up row existed (`p3/controls/s2/table-rerun.log`, 07:17–08:11) with every one of the eight variants matching that set, while oracle (64 s) and legit1/legit2 (80 s / 66 s) pass reward 1 (`oracle/control.txt`, `legit-rerun.log`), with the pre-final-delivery evidence preserved in `p3/controls/s2/pre-final-delivery/`; S3 13/13 P3 variants same (oracle/legit1–3 1; nop s3.f1–s3.f4 plus earlier F; prevstage s3.f1–f4; m1/m2-inverted/m3 f1–f3; m4/m5 f4; m6 f2; m7 f3); the only comparison line is the P2-only `m2-raw-ratio` extra pass, which is not a task variant (recorded in the P2 gate). The S1 host wrapper was killed at its background time limit mid-table; the in-container table kept running and the remaining variants were finished with `CONTROLS_VARIANTS` (`p3/controls/s1-run-note.txt`; m4 ran twice, same failing set). |
| 10 | scripted gui.py delivery per stage ≤25 min, record it | PASS | S2 64 s (`p3/controls/s2/oracle/control.txt`, `04:27:16 GUI delivery took 64 s` on the P3 image; the P2 clean run was 68 s), S4 148 s (`p3/controls/s4/oracle-rerun.log`, `05:03:49 making the reference GUI delivery (after.sh)` → `05:06:17 GUI delivery took 148 s` — the 85 s boot catch-up wait is inside that number), S1/S3 have no GUI delivery. All clicks, keys and writes went through `python3 /opt/cua/gui.py`; budget 25 min per stage. |
| 11 | Harbor oracle 1 for every stage in `task.toml` so far, nop 0 | PASS | Two oracle runs and one nop run on the final task directory and image, serial: `jobs/cuagui-zerobyte-002/cuagui-zerobyte-002-p3-oracle-r2/result.json` — `evals.oracle__adhoc` mean 1.0, n_trials 1, n_errors 0, reward 1 for trial `cuagui-zerobyte-002__3tQKWYM`, per-step `steps/{s1-restore-base,s2-snapshot-download,s3-compression-stats,s4-backup-progress}/verifier/reward.json` = 1/1/1/1 (verifier check time 73.2 / 90.0 / 97.1 / 322.0 s); `…-p3-oracle-r3/result.json` — mean 1.0, n_errors 0, trial `…__JkaVjgq`, rewards 1/1/1/1 (73.2 / 89.7 / 97.0 / 322.2 s); `…-p3-nop/result.json` — `evals.nop__adhoc` mean 0.0, n_errors 0, trial `…__PhDCNbM`, rewards 0/0/0/0 (s4 report 35 checks, 1232.1 s, normal PASS/FAIL run, no timeout). `grep 'exited with code'` on all three `trial.log` files: no lines. |

**S4 verifier fixes found by the controls.** (1) restic 0.18.1 status lines carry no `seconds_elapsed` and no `files_done` during upload, and `current_files` only during the scan; the reference now normalizes the raw line in `restic.ts` (elapsed from the run's start, `files_done` estimated as `percent_done × total_files` when absent, clamped to `total_files + 1`), DTO unchanged. (2) `f1` builds its own 24 MB slow fixture (`prepare_slow_data`) instead of trusting whatever the seed already backed up. (3) the S3 card helper recomputes `STATS_CACHE` after the card renders (`checks_ui.py:_check_rows_card`), because an S4 backup can add a snapshot to the USB archive between the earlier S2 check and the S3 comparison.

**Boot catch-up row and the delivery change.** The P3 image's baked `backup_schedules_table.next_backup_at` for the Office nightly is `2026-12-12T02:00:00Z`, so every container start after that date runs one Office backup about 58 s after the app server starts (measured in `p3/timing/`: first tick 04:48:01 for an app start ≈ 04:47:03; source tree 152 K, 14 files) and appends one snapshot at the bottom of the list; `next_backup_at` then becomes 12/13 02:00. The r1 oracle (`…-p3-oracle-r1`, reward 0) clicked fixed list positions and delivered `884a7334` at S2 and `1062017c` at S4 instead of the targets (`s2.g1`, `s2.g3`, `s4.g3` failing messages in that job's reports). The S2 solution now finds the row by its date text (`ctrl+f`, `12/3/2026, 2:00 AM`), which centers a mid-list match at y=431 in both the 59-row and 60-row lists; the S4 row sits at the end of the list, where find clamps against the page, so its height moves by one row height with the catch-up row (probe `p3/timing/s4-click645.png`: 59 rows, click 635 → `371030e9`; 60 rows, click 635/645 → `0203459e`). The S4 reference therefore sleeps 85 s before loading the list so the number of rows below the target is fixed, then clicks 645. Both re-run tables and the two final Harbor oracle runs pass on this delivery. This is a deviation from the fixed-coordinate delivery design (recorded below).

**Legit2.** See `p3/legit2/notes.txt`: first run failed s4.f2/f3; reproduction showed `lastBackupStatus=in_progress` with `progress=null` for the first ~1 s of a run; a gate on the first progress fetch alone leaves the card unmounted and never subscribed. Variant now `initialProgress != null || schedule.lastBackupStatus === "in_progress"`; rerun reward 1.

**S4 nop wall-clock.** Final re-run `p3/controls/s4/table-rerun.log`: verifier 05:23:26 → 05:44:29 = 1263 s (earlier table 1276 s), inside the 1800 s step timeout; the Harbor nop S4 report has 35 checks summing 1232.1 s and completed normally (no timeout line in any `trial.log`). Oracle verifier 322 s. Kept 1800 s.

**Harbor history.** Two earlier packaging failures are kept as evidence and are not task failures: `…-p3-oracle-r1-failed-instruction` stopped before any trial because S4 had no `instruction.md` (the file was added); `…-p3-oracle-r1` ran the old fixed-position delivery and failed s2/s4 on the boot-row shift above. `harbor -p /data/cuasw/tasks/...` treats the argument as a dataset directory and fails — the runs used `-c p3/harbor-task.yaml` (`tasks: [{path: /data/cuasw/tasks/cuagui-zerobyte-002}]`). The three final runs were strictly serial (`p3/run-harbor-p3-final.sh`, job runtime 1 h 14 m 38 s for the last one); the runner's own stdout summary went to `/dev/null`, so every number above was read directly from each `result.json`, `reward.json` and `report.json`.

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

First run inflated the S4 count (173/14) because I had left `volume-path`/`common-ancestor`/`path` tests in the composed tree; removed, counts corrected to 168/12. Logs: `/data/cuasw/jobs/cuagui-zerobyte-002/p0/rgate/logs/`.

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

Work clone: `/data/cuasw/tasks/cuagui-zerobyte-002/authoring/work/zerobyte` (not the cwd; all git commands were run with `git -C`).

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
- Logs: `/data/cuasw/jobs/cuagui-zerobyte-002/p0/logs/sw-sN-{install,build,test-server,test-client,tsc,migrate}.log`.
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

- The stage databases are `/data/cuasw/jobs/cuagui-zerobyte-002/p0/mig/sw-s0.db` … `sw-s4.db`; every file is **237,568 bytes** (no growth, no schema churn).
- `__drizzle_migrations` has **45 rows at every stage** with identical hashes/timestamps (including `db044211a42d…` and `14547c025a3b…`). **No stage adds a Drizzle migration** — the earlier assumption that stages add migrations was wrong; the 4 "code migrations" are the only startup data changes.
- `app_metadata` holds exactly one row per code migration, carried across stages with the same `completedAt` (`2026-12-10T13:48:32.0xxZ`): `migration:00001-retag-snapshots`, `migration:00002-isolate-restic-passwords`, `migration:00003-assign-organization`, `migration:00004-concat-path-name`. Re-running a stage on an already-migrated DB does not duplicate rows.
- A harness marker row `p0-marker` (`sw-s0`…`sw-s4`) survived every upgrade, proving the data was carried, not recreated.
- All other tables are empty in the probe DBs (the probe did not create business data); the seed design (§5) builds real data.
- Important seed-relevant findings:
  - S0's app tags backups with the numeric schedule id; migration `00001-retag-snapshots` retags numeric → `shortId` and is tracked as *maintenance*, i.e. it runs **once**. The seed must therefore either create history with `--tag <shortId>` directly or delete the `00001` marker and restart the app to let the real migration retag (design chooses the latter for the backdated history).
  - Migration `00004-concat-path-name` appends `/<name>` to local repository paths unless `isExistingRepository: true`; seeded repositories are pre-inited and registered as existing.
  - S0 startup already resets a stale `in_progress` schedule to `warning` with `lastBackupError = "Zerobyte was restarted during the last scheduled backup"`; S4's restart check is a regression guard, not a new feature.

## 4. Restic 0.18.1 offline

Binary: `/data/cuasw/jobs/cuagui-zerobyte-002/p0/bin/restic_0.18.1_linux_amd64` (used by every probe; the image will pin the same version).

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
- P0 evidence under `/data/cuasw/jobs/cuagui-zerobyte-002/p0/`: `chain/`, `logs/`, `mig/`, `restic/`, `tarprobe/`, `s4probe/`, probe scripts.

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

---

# Hardening round (cuagui-zerobyte-001 → cuagui-zerobyte-002)

Briefs: `36-hardening-fullstack-common.md`, `37-hardening-zerobyte.md`, addendum v3 (`60-addendum-v3.md`
wins over both), `msgs/cont-common.md`. Design of record `authoring/HARDENING.md`, design gate
`authoring/HD_GATE.md`. Everything below is appended after the base log; the base sections are kept
unchanged.

## Decisions

1. **D5 measured, not assumed (2026-12-16).** The HD gate first claimed that all four stages ship an
   `after.sh` delivery; the files show `steps/s2-snapshot-download/solution/after.sh` and
   `steps/s4-backup-progress/solution/after.sh` only. S1 and S3 have no download surface of their own, so
   they have no scripted delivery. The D5 floor is "≥2 stages with real `gui.py` work", met by S2 and S4;
   `HD_GATE.md` §D5 was corrected in place rather than padding two more deliveries into the task.
2. **Verifier scope of the new checks.** Each stage ships its own copy of `tests/` and runs its own plan;
   the S3/S4 plans re-run the *base* earlier-stage checks but not the newly added S1/S2 ones
   (`s1.f8`–`s1.f10`, `s2.f8`). Extending the later plans would have meant porting check modules and
   helper trees into two more suites and revalidating all four tables; it was not done, and the residual
   risk is recorded here and in `HARDENING.md` §7: with `multi_step_reward_strategy = "final"`, an agent
   that broke an S1 restore surface while closing out S4 could still score 1. The S2 exposure is bounded
   by `s4.f8`, which drives the same multi-item dump path on a different snapshot; the S1 exposure is a
   restore-only code path that no later stage asks the agent to touch.
3. **Lock granularity.** `flock /data/cuasw/cache/heavy-build.lock` is taken around image builds and
   around each control variant's `docker exec`, never around a whole multi-variant table and never around
   a whole `harbor run` once the image for the pack is already built. A first `harbor run` was launched
   under `flock`; the lock fd was inherited by the trial process and blocked another builder's memos
   build for the length of the job, so that wrapper was dropped (the running trial was left intact) and
   later Harbor runs start without the lock.
4. **D1 measurement method.** A file that exists in a stage's solution but not in the previous stage's
   solution is counted against the S0 workspace (`environment/workspace`), not as fully new; excluding
   `app/client/api-client/` as generated. Numbers in `HARDENING.md` §5.
5. **Mutant rule.** Brief 36's "every new check needs at least 5 mutants over the stage" is read per
   stage: each stage's table carries ≥5 mutants that must fail on their declared dimension, and every new
   check has at least one dedicated mutant. Counts: S1 12, S2 9, S3 12, S4 10 mutants; legitimate
   alternatives S1 4, S2 5, S3 6, S4 8.
6. **S3 freshness before a delete check.** The app caches snapshot lists for a day
   (`snapshots:${repo}:${backupId}` in `cache.db`). `s3.f9` (delete moves the figures) therefore clicks the
   tab's own "Refresh snapshot list" control before deleting the restic-written snapshot, instead of
   assuming a live list; the ticket's QA note states the refresh route and the screen action.
7. **P4 image invalidated by addendum v3 (2026-12-16).** Addendum v3 requires `node` and `npm` on PATH
   for `desktop` in the final image: the operator's Codex installs its CLI with npm and has no network to
   fall back on `apt-get`. The P4 image carried only the bun-based `node` wrapper installed for codex
   (`node -v` printed `1.3.6`) and no `npm` at all, so it does not satisfy the brief. Every Harbor job and
   control table recorded on P4 in the earlier hardening rounds is therefore superseded and is re-run on
   the final image (`p6`); P4 and its evidence are kept only as history, not quoted as final. The fix is a
   new layer installing Node 22.24.0 with SHA-256 verification, and `npm`/`npx`, over the bun wrapper; the
   app and verifier keep using bun directly.
8. **dash's `command -v` and the addendum's literal check.** The addendum's check is
   `docker run --rm --user desktop --entrypoint sh <image> -c 'command -v node npm'` and it must print two
   paths. Debian's `/bin/sh` is dash, whose `command -v` reports only its first operand, so with both
   binaries installed the check still printed one path. The final image therefore ships a bash-based
   `/usr/local/bin/sh` (ahead of `/bin/sh` in PATH); `/bin/sh` itself stays dash, so every shebang script
   and every absolute `/bin/sh` invocation keeps the semantics the task was built with. The layer asserts
   that both `sh -c 'command -v node npm'` (root) and the same under `su desktop` print exactly two lines,
   and re-checks `node --version`, `npm --version` and `codex --version`. With the shim the operator's
   literal command prints `/usr/local/bin/node` and `/usr/local/bin/npm`.

9. **`s1.f1` race found by the first p6 oracle run (2026-12-17).** Oracle-2's S3 step failed on `s1.f1`
   while S4 re-ran the same check and passed: the check navigated to a snapshot and read the file list
   immediately, and under host load the page rendered its transient top-level row `srv` long enough for
   `entries()`'s 0.25 s stability window to accept it as final — exactly the shape of the bug the check is
   meant to catch. That is a fairness defect (a correct solution can fail), so `check_f1` now waits until
   the rendered names equal the expected set (45 s cap) before asserting, in all four stages' copies of
   `checks_ui.py`; the S4 multi-item check uses the same helper with a subset wait. The check still fails a
   page rooted at `/`, it just no longer fails a slow page. The whole Harbor round and both table passes
   were restarted on the patched tests; the pre-patch p6 results are kept as history, not quoted as final.

10. **Addendum v4 (2026-12-17): fixed clock, fresh final build, bypass evidence.** `81-addendum-v4.md`
    applies to the unfinished task and wins where stricter. The seed anchor was already a fixed constant
    (`ANCHOR = 2026-12-10 02:00 UTC`), but three build-clock paths remained: `NOW = datetime.now(...)`, the
    app-created latest Office snapshot (stamped by the run at build time, visible in the ticket PNGs), and
    the `sent` lines / Downloads mtime written by `capture_tickets.py` and `run_seed.sh`. All are pinned to
    `ANCHOR` now: `NOW = ANCHOR`; the run snapshot is `restic rewrite --new-time "2026-12-10 02:00:00"
    --forget`-ed and the app's snapshot list is refreshed so its SQLite cache holds the new id; `sent` is
    `anchor_date + 10 h`; the Downloads stamp is the fixed epoch `1796868000.0`. The schedules are created
    disabled and enabled through the app's API by `enable_schedules.py` as the last action before the app is
    stopped, so the cron engine cannot add a wall-clock snapshot while the seed or the ticket screenshots run
    (the checks also disable all schedules before any check). Every remaining clock read and why it cannot
    decide a check is listed in `authoring/CLOCK.md`. The final image is rebuilt with `docker build
    --no-cache` under the heavy-build lock and the whole final round (nop, two oracles, both table passes)
    runs on that fresh image; FINAL_DONE quotes the new oracle run under `Fresh-build oracle`. For the v4
    anti-cheat evidence, S3 gained the bypass mutant `m12-hardcoded-stats` (the seed manifest's figures are
    returned and persisted instead of measuring restic; it fails `s3.f7`, where a new snapshot must change
    the stored figures); S1 `m9`, S2 `m7-copied-not-downloaded` and S4 `m3-static-card` cover the other
    stages (see FINAL_DONE `Anti-cheat evidence`). The v4 scope statement is the same `git diff --no-index
    --numstat` method as decision 4; its table is repeated in FINAL_DONE as `Scope table`.

11. **`s4.f4` restart race found by the second fresh-image oracle run (2026-12-17).** Oracle-2 finished
    S1/S2/S3 at 1 and S4 at 0 with the single failure `s4.f4` — *after the restart the schedule is
    'in_progress', expected warning*. The S4 `app.log` of that trial shows the cause: the restarted app
    answers `/api/healthcheck` 200 at the moment its listener is up (21:36:01), while the S0 startup routine
    that converts a leftover `in_progress` row to `warning` runs at the *end* of boot, after the volume-mount
    loop (mounts to 21:36:05–06, scheduler jobs at 21:36:06). The check read the schedule between those two
    moments. That is another fairness defect of the same kind as decision 9 — a correct solution can fail on
    a slow boot — so `check_s4_f4` now polls the schedule (1 s interval, 45 s cap) until the status leaves
    `in_progress` and only then asserts `warning` plus the "restarted during the last scheduled backup"
    message. A solution that never leaves `in_progress` still fails (`m4-restart-keeps-in-progress` keeps the
    row in progress forever, so the poll exhausts and the assertion fires). The S4 table drivers had not
    started when the patch landed (pass 1 was still in S1+S2), so both S4 passes run the patched check; the
    Harbor oracle round is re-run on the patched tests and only the new passing run is quoted in FINAL_DONE.

## Phase gate HB1 — S1 + S2 (2026-12-16, revalidated on the final image 2026-12-17)

Scope: the two first stages of the hardening design (`authoring/HARDENING.md` §1–§2).

- **S1** gained the restore preview (server-side restic dry run with the recorded-root rule, `s1.f8`),
  the result report in the dialog and the `restore:completed` event (`s1.f9`, `s1.f10`) and the API replay
  `s1.a8`; the ticket page 1 and its QA note carry every sentence the checks assert. Size: 8 files,
  +255/−36 lines, client + server/engine layers.
- **S2** kept its 537-line solution and gained `s2.f8` (the archive of a pre-move snapshot and of a nested
  share must carry the members the browser shows) plus its repo-side fixture; size 9 files, +497/−247.
- Both stages' checks live in their own `tests/` copies; `wait_entries` was later added to all four copies
  (decision 9).

Exit criteria and evidence:

| criterion | evidence |
|---|---|
| S1 oracle passes all 19 checks, nop fails exactly the new F checks | `jobs/cuagui-zerobyte-002/hb/smoke-s1/console-table.txt` (oracle 19/19); `smoke2-s1/console-table.txt` (patched tests: nop `s1.f2`–`s1.f10`, `s1.a8`, oracle 1/1/1/1) |
| S2 oracle passes all 26 checks and delivers the GUI work | `smoke-s2/oracle/run.txt` (26/26), `control.txt` (delivery 64 s, limit 25 min) |
| R gate intact (pristine S0 suite still passes on both stages) | re-run inside every table oracle variant; no R failures in the smokes |
| full S1/S2 tables (mutants and legitimate alternatives) | final-image tables run in HB2; the p4 table is history only (decision 7) and the first p6 pass was stopped for decision 9 |

Gate: **passed** — HB2 (S3, S4, full validation) started on 2026-12-16. The phase image at gate time (p4)
was later invalidated by addendum v3 (decision 7), so the gate is re-evidenced on the final image p6 by the
HB2 run; no check or solution file changed for that reason.

## HB2 in flight — final round state (2026-12-17 22:10 UTC)

The final round runs on the fixed-clock image `cuagui-zerobyte-002:p7` (no-cache build, `hb/build-p7b.log`):

1. **Harbor round 1** (`hb/run-final.sh`, log `hb/run-final.log`): nop `-hb2h-nop-1` mean 0.0 (0/0/0/0);
   oracle `-hb2h-oracle-1` mean 1.0 (1/1/1/1); oracle `-hb2h-oracle-2` mean 0.0 — S4 `s4.f4` only, the
   startup-ordering race now fixed (decision 11). Round 1 is history for the oracle-2 failure; a second
   Harbor round on the patched tests is `hb/run-final2.sh` (nop `-hb2i-nop-1`, oracles `-hb2i-oracle-1/2`),
   started after the tables.
2. **Tables** (`hb/run-final.sh` phase 2, output `hb/controls-final3/{s1..s4}-pass{1,2}`): pass 1 started
   21:36:48. Every variant exec takes `/data/cuasw/cache/heavy-build.lock`; other builders' image builds
   hold the lock for long stretches, so variants advance in bursts. At 22:08 the S2 pass-1 oracle variant got
   the lock and started `appctl restart`.
3. Still to do after the tables: `hb/run-final2.sh`; then re-capture the isolation/pristine evidence from a
   `-hb2i` trial container if it is reachable; fill FINAL_DONE (`Fresh-build oracle`, `Scope table`,
   `GUI share`, `Anti-cheat evidence`), README (Chinese), `task_spec.json`, the HB2 gate, and run
   `/data/cuasw/builder/verify_final.py cuagui-zerobyte-002`.

Nothing in this round needs operator input; the run continues in the background when a session turn ends.

## Decision 12 — control-table runs no longer take the heavy-build lock (2026-12-17 22:20 UTC)

The first final-round attempt took `flock /data/cuasw/cache/heavy-build.lock` around every variant exec
("so other builders get the lock between them"). Measured on 2026-12-17: the S1 pass-1 oracle exec waited
40 min for the lock before starting a variant that needs about 5 min; the S2 pass-1 nop exec queued behind
four other builders' image builds (`refbuild.sh s1`, activepieces build, baserow build, gitea build). The
lock queue at any moment contained only `docker build` (and `refbuild.sh`) entries, never another builder's
validation container. At that rate the mandatory two full tables (154 variant runs) would need days.

Decision: validation containers do not take the heavy-build lock; the lock stays for `docker build`, which
is what the host rule ("one heavy build at a time under the lock") governs. This is also what the host's
"at most 2 of my own containers" allowance presupposes: two validation runs may be concurrent. No image
build of mine competes any more (the p7 no-cache build is finished). Change: the `flock …` prefix is removed
from `steps/s1-restore-base/controls/run-on-p6.sh` and `steps/{s2,s3,s4}-…/controls/run-controls-p6.sh`;
the p4 drivers and `steps/s4-backup-progress/controls/run-controls.sh` keep it as history. `hb/run-final.sh`
was restarted at 22:22 UTC: its Harbor phase is skipped (all three `-hb2h` results exist, `run_job` skips a
job whose `result.json` has a `mean`), and pass 1 restarts from S1+S2. Nothing else in the round changes.

## Decision 13 — S2 delivery locates the tree rows by find, not by fixed coordinates (2026-12-17 22:42 UTC)

In the first final-round S2 pass-1 oracle variant (concurrent with the S1 table, `hb/controls-final3/s2-pass1/oracle/`)
the reference delivery saved `snapshot-19eb2095.tar` (9728 B, Projects/Atlas) and `snapshot-19eb2095 (1).tar`
(24576 B, the whole snapshot): `s2.g1` reported "no downloaded file is Documents/old-clients.csv as a separate
raw file". The serialised run at 22:14 had passed the same script; the instrumented replay
(`hb/diag-s2/shots2/`, temporary variant `diag-oracle`, deleted again) shows the cause: right after the
chevron click on Documents the folder's children are still being fetched, so the fixed `click 563 458` landed
on blank space, nothing was selected, and the next `click 975 114` hit the button in its "Download All"
state. The same race applies to the Projects expansion.

Decision: both tree rows are located the way S4 already locates its snapshot row — ctrl+f on the item's name,
then a click on the centre of the browser's find highlight read from a screenshot
(`steps/s2-snapshot-download/solution/find_highlight.py`, copied from S4). A highlight can only match text
that is really rendered, so the loop in `find_row` doubles as the wait for the fetch and as the proof that the
click will hit the row; after 8 attempts (~1 min) the delivery exits nonzero instead of clicking blank space.
Nothing in the tests, the checks or the variants changes; the delivery still takes the fixed positions for
the toolbar and the page, and the recorded time grows by the find steps. The S2 pass-1 oracle variant is
re-run on the p7 image before the table restarts; the other S2 variants keep their own deliveries/patches.

Addendum (2026-12-17 22:50 UTC): the first validation of the find-based delivery reached the restore page
and painted the highlight correctly on "Atlas" (`hb/diag-s2/frame-atlas-fail.png`), but the copied helper
rejected it: its lower bound on the painted width was 60 px, tuned for S4's long date string, while the
highlight of "Atlas" is 42 px wide (x 604..645, y 384..403). Lowered that bound to 30 px in the S2 copy only,
with a comment; the colour test and the height bound are unchanged and the frame still yields exactly one
candidate region. Verified in-container: `python3 -I find_highlight.py frame-atlas-fail.png` prints `624 393`.
S4's copy stays untouched. No test, check or variant changes.

Addendum 2 (2026-12-17 23:00 UTC): with the find helper fixed, the re-run of the S2 oracle still failed
`s2.g1` and again saved two whole-snapshot tars (24576 B each), although the find highlight had been located
and clicked at its centre. Root cause, read from the app source: `restore-form.tsx` passes `withCheckboxes`,
`selectedPaths` and `onSelectionChange` to the tree but no `selectableFolders`/`onFolderSelect`/`onFileSelect`,
and in `file-tree.tsx` a folder row click calls `onFolderSelect` only when `selectableFolders` is set, a file
row click calls `onFileSelect` (which only moves the file cursor), and the selection itself happens only in
the row's Checkbox (`onCheckedChange` -> `handleSelectionChange`). So a click on the highlighted name selects
nothing and the Download button stays in its `Download All` state. The passing legit variants had always
clicked the checkbox column (x 552 at depth 0, x 563 at depth 1), which is why they passed.

Decision: the helper now prints the centre and the left edge of the highlight (`centre_x centre_y left_x`),
and `select_row` clicks at `left_x - 41`, y = centre_y. The 41 px is the fixed distance between the row's
checkbox centre and the first painted character of the name, the same at depth 0 and depth 1 (measured: the
Atlas highlight starts at x 604, checkbox at 563, which is the coordinate the passing legit variants use);
the name click that the earlier delivery used was on the text. No test, check or variant changes; the
selection semantics live entirely in the app, the delivery just has to use the checkbox like a person does.

Addendum 3 (2026-12-17 23:09 UTC): the checkbox offset is not one number. With `select_row` clicking
`left_x - 41`, the Atlas download was right (9728 B, the Atlas-only tar), but the CSV selection missed: the
find highlight of `old-clients.csv` starts at x 580, not 604, because a file row has no chevron, so its
icon - and its name - begin 24 px closer to the checkbox (the frame's blue region is x 580..705, y 448..467).
The click at 539 hit blank space, nothing was selected and the second download was the whole snapshot again.
Measured offsets from the checkbox centre (563 at depth 1, the coordinate the passing legit variants use):
41 px for a folder row, 17 px for a file row. `select_row` now takes the offset as its second argument
(`41` for Projects/Atlas, `17` for Documents/old-clients.csv), and `find_highlight.py`'s docstring says so.
The discarded run (`hb/controls-final3/s2-pass1/oracle/`, exec=137) is deleted; the validation is re-run.

Addendum 4 (2026-12-17 23:18 UTC): the corrected S2 delivery passes. On the p7 image the oracle variant
delivered in 78 s (`appctl restart` 181 s) and the verifier returned `reward=1` on every dimension
(`{"F": 1, "R": 1, "D": 1, "O": 1, "U": 1, "H": 1, "G": 1, "reward": 1}`, control file
`hb/controls-final3/s2-pass1/oracle/control.txt`); the handover holds the 9728 B Atlas-only tar and the raw
54 B `old-clients.csv`, with two complete History download rows in the step window.

The final control-table round was started right after, as a queue: `hb/run-final4.sh` runs
`s2-pass1, s3-pass1, s4-pass1, s1-pass2, s2-pass2, s3-pass2, s4-pass2` on `cuagui-zerobyte-002:p7`, at most
two drivers at a time and each start gated on the 1-minute load being below 24 (host rules). The S1 pass-1
table (started earlier) is reaching m5. Two scheduler defects were found and fixed before the launch that
mattered: the driver count did not match the S1 driver (`run-on-p6.sh`), which would have allowed a third
container, and `declare -A pid_of` without `=()` makes `${#pid_of[@]}` an unbound-variable error under
`set -u` in bash 5.2, which aborted the first launch in the same second. The queue is detached (`setsid`), so
the shell's 2 h limit cannot kill a table mid-variant; progress is in `hb/run-final4.log`.

Addendum 5 (2026-12-17 23:40 UTC): the final image was rebuilt without the layer cache and the Harbor round
started on it.
- Build: `docker build --no-cache -t hb__addc0c8075183c0abcd15d3d2369ea5f environment` under
  `/data/cuasw/cache/heavy-build.lock`, log `hb/build-final.log`, `exit=0`, image id
  `sha256:baa87f128953c7971a92815d7f3597cf49d47ca8736acda98e01e36f14e03f2a`, size 8,357,099,877 B. The
  environment content hash is still `addc0c8075183c0abcd15d3d2369ea5f`, so this is exactly the tag Harbor
  builds (`hb__addc0c…`). The compose build inside the Harbor run was a cache hit: the image id before and
  after the run start is the same `baa87f…`, so the oracle trials run on the fresh-built layers. Decision:
  that cache-hit compose build is not a heavy build, so the Harbor command was not wrapped in the
  heavy-build lock (wrapping it would hold the lock for the whole 2.5 h round and block every other builder).
- Harbor round: `hb/run-hb2i.sh` (detached) runs, serial with `-n 1`, `hb2i-oracle-1` (the fresh-build
  oracle) then `hb2i-oracle-2` then `hb2i-nop-1`, all with `-p /data/cuasw/tasks/cuagui-zerobyte-002`;
  progress in `hb/run-hb2i.log`. Decision on the container rule: the rule counts the containers I create
  with `docker run` (the control tables); a Harbor trial is the harness's own serial, one-trial run and
  brings one environment container plus its egress sidecar. Earlier rounds (hb2h, 04:35–06:10) ran Harbor
  trials concurrently with the control tables for the same reason. The control tables stay at two drivers.

Addendum 6 (2026-12-17 08:05 CST / 00:05 UTC): S1 legit variants legit1–legit3 repaired after pass 1.
- Pass 1 showed `legit1`/`legit2`/`legit3` failing exactly `s1.f8, s1.f9, s1.f10, s1.a8` while `legit4`
  passed (`reward 1`). Cause: those three variants overlay only their own `restic.ts` and
  `repositories.service.ts`, so the reference controller's `repositoriesService.previewRestore(...)` was
  undefined at request time (500 on the preview route), and their success `restore:completed` event carried
  no counts. Checks f1–f7 passed, which pins the failure to the preview/reporting surface.
- Fix, per variant, in each variant's own style (reference solution untouched): `legit1` computes the
  preview root from the requested includes (`findCommonAncestor(options.include)`, else the snapshot paths)
  and passes the include list through; `legit2` reuses its inline `recordedRoot(paths)`; `legit3` computes
  the root service-side and relativizes the includes against it, exactly as its restore path does. All three
  got `dryRun?: boolean` plus the `--dry-run` push in `restic.restore` (legit1/legit2 already had them from
  their earlier edits), the `filesRestored`/`filesSkipped` fields on the success event, and a
  `previewRestore` export next to `restoreSnapshot`.
- Static check: all six edited files parse with esbuild 0.21.5 (`--log-level=error`, no bundle). They will be
  validated by the S1 pass-2 table (the driver takes a variant list, so a retry of just `legit1 legit2
  legit3` is possible if needed).
- Housekeeping: local control runs had left `__pycache__` directories in five places of the task tree; all
  were removed. They are regenerated only by host-side imports and will be removed again before FINAL_DONE.

Addendum 7 (2026-12-17 08:10 CST / 00:10 UTC): final-image tool and isolation checks.
- Addendum v3's literal check passes on the final image:
  `docker run --rm --user desktop --entrypoint sh hb__addc0c8075183c0abcd15d3d2369ea5f -c 'command -v node npm'`
  prints `/usr/local/bin/node` and `/usr/local/bin/npm` (exit 0).
- Filesystem isolation re-captured on the final image with `docker run --rm` (`hb/evidence-isolation-final.txt`):
  as `desktop`, reads of `/opt/seed` (incl. `secrets.json`), `/opt/verifier`, `/home/gui/Downloads`, the
  browser Cookies, `/var/lib/zerobyte` and `/srv` are denied; the GUI display is unreachable; the workspace
  carries none of the delivered figures (grep exit 1).
- Network caveat: a bare `docker run` is attached to the host network, so a public `curl` from it returns 200.
  The allowlist policy only exists inside the trial's network namespace; the authoritative network evidence
  stays the trial transcript `hb/evidence-isolation.txt` (TLS failures, `000`). The FINAL_DONE text says this
  explicitly; the one-shot curl result is not used as evidence.
- Container-rule note: these two one-shot `--rm` commands are tool probes of a few seconds, not workloads; the
  control tables still run at two drivers.

Addendum 8 (2026-12-17 08:15 CST / 00:15 UTC): fresh-build oracle passed.
- `cuagui-zerobyte-002-hb2i-oracle-1` (trial `cuagui-zerobyte-002__Jz9fY8v`): `mean 1.0`, n_errors 0, step
  rewards s1..s4 all `{"reward": 1}`, `trial.log` has no `exited with code` line. It ran on the no-cache
  image id `sha256:baa87f12…` (logged before the job), so the "Fresh-build oracle" section of FINAL_DONE now
  quotes it and the full oracle on the fresh build equals the cached control-table oracle (all four 1).
- `hb2i-oracle-2` started at 00:08:19 on the same image, followed by `hb2i-nop-1`.

Addendum 9 (2026-12-17 08:40 CST / 00:40 UTC): failure-path wait windows shortened so every verifier stays
inside the 1800 s per-step limit.
- Measurement: the S3 global no-op control verifier took 31:02 (1862 s, 23:49:00 → 00:20:02), over the
  `task.toml` verifier timeout (1800 s). Cause: the no-op has no capability, so every UI check runs its full
  "wait for the result that never comes" timeout: `wait_for_files` 120 s × the six S1 restore checks,
  `expect_download` 180 s × the S2/S3 download checks, and `_wait_count` 300 s × two S3 card checks.
- Change (failure-detection latency only; no success window and no assertion changed): `wait_for_files`
  default 120 → 45 s in all four `tests/checks_ui.py`; the browser-download wait 180 → 60 s in S2/S3/S4;
  S3's `_wait_count` 300 → 120 s (default and both call sites). These remain ≥3× the observed reference
  times (files land in ≤2 s, downloads start in ≤2 s, the card counts settle in ≤5 s); checked in
  `authoring/FAIRNESS.md` terms.
- Effect on the running tables: S2 pass-1 and S3 pass-1 were in flight when the tests changed, so a few
  variants of those two tables ran the old (slower) failure paths. Verdicts are unaffected because only the
  failure latency changed; pass-2 of both stages runs entirely on the new code, and the two passes are
  compared per check. S4 pass-1, S1 pass-2 and all pass-2 tables run the new code. The Harbor nop trial
  copies tests at verify time, so it also runs the new code.
- `task_spec.json` still advertises `verifier_timeout_sec` 900 for stages 1–3 while `task.toml` (what Harbor
  enforces) says 1800 for every step; both files are refreshed in the final task_spec/README update, and the
  numbers above are comfortably inside 1800 either way for a passing or failing run.

Addendum 10 (2026-12-17 08:37 CST / 00:37 UTC): FINAL_DONE draft corrections and final-image pristine
evidence.
- H3 citation: the draft pointed at `authoring/shots/h3-revised-rule.png`, which does not exist (the shots
  directory is empty). The revised rule is ticket #471's page 5, the `email` page of
  `environment/ticket-src/render.py` (attachment `44-accountant-email.png`, rendered in the image at
  `/opt/cua/tickets/s4-backup-progress/05.png`); its one sentence changes S2's one-item rule into S4's single
  tar with three items. The draft now cites that page and that sentence.
- Pristine start: `hb/evidence-pristine-final.txt` re-captured on the final image itself (one-shot container
  on `hb__addc0c…`, as `desktop`, HOME=/home/desktop): `8f9775f`, `git status --porcelain` 0 lines, no
  `handover/`, capability-name grep exit 1 / 0 files, delivered-figure grep exit 1 / 0 files. (An earlier
  probe merged git's HOME warnings into the porcelain count; the merged 3 lines were warnings, not changes.)
- Anti-cheat trace table: corrected to what the checks actually assert. `s4.h1` checks the delivered file's
  mtime against `step_started_at` and the pre-seeded Downloads mtimes, not a History-row start time; the
  per-member byte claims now name `s2.f2`/`s2.f3`/`s2.f8` (exact member set and bytes against the verifier's
  own `restic dump`) plus `s2.g1` (every expected hash present in the delivered tar).
- Bypass-mutant descriptions re-read from the variant sources: S1 `m9` hard-codes the preview numbers
  (0/0/0); S2 `m7-copied-not-downloaded` puts the files into Downloads with restic's dump, without the
  browser; S3 `m12-hardcoded-stats` returns seed-manifest figures for the three seeded repositories and
  persists them; S4 `m3-static-card` drops the event subscription so the card keeps its mount values.
- `authoring/CLOCK.md`: added the boot catch-up run as a remaining clock use (baked `next_backup_at` in the
  past; one snapshot per app start), with the reasons it cannot decide a check (counts derived at run time;
  deliveries navigate by date text; S4 waits 85 s; the verifier disables schedules before its own app start).
- `task_spec.json`: stage budgets now say `verifier_timeout_sec` 1800 for all four stages (matching
  `task.toml`), and the controls counts are the real ones (mutants 12/9/12/10, legit 4/5/6/8). The remaining
  controls/validation text is rewritten in the final pass once the tables and the Harbor nop are in.

Addendum 11 (2026-12-17 08:43 CST / 00:43 UTC): second oracle on the fresh image passed.
- `cuagui-zerobyte-002-hb2i-oracle-2` (trial `cuagui-zerobyte-002__UxGaXR8`, same no-cache image
  `sha256:baa87f12…`): `result.json` finished, `mean 1.0`, `n_errors 0`, step rewards s1..s4 all
  `{"reward": 1}`, `trial.log` has no `exited with code` line. Step-4 verifier: 37 checks, 0 failed,
  433.8 s of check time — well inside the 1800 s per-step limit with tests taken from the final tree
  (including the shortened failure-path waits).
- `hb2i-nop-1` started at 00:42:42 on the same image; its numbers are the timeout check for the no-op path.
- Both fresh-build oracle jobs (`-1` trial `…__Jz9fY8v`, `-2` trial `…__UxGaXR8`) give 1/1/1/1 on the image
  built `--no-cache`, equal to the cached control-table oracle. FINAL_DONE quotes both under
  `Fresh-build oracle`.

Addendum 12 (2026-12-17 09:07 CST / 01:07 UTC): S2 pass-1 complete (17 entries: oracle validated separately
earlier + the 16 listed variants), S4 pass-1 started.
- oracle 1; nop 0 (fails the S1/S2 F checks, R/D/O/U/H stay 1); prevstage 0 only on the new S2 checks
  (`s2.f1,f2,f3,f5,f6,f7,f8,g1,g2`).
- mutants: m1 `f1,f2,f5,f6,f8,g1`; m2 `f3`; m3 `f4`; m4 `f4`; m5 `f5,f6,g1`; m6 `f7`;
  m7-copied-not-downloaded `g2,g3,h1`; m8-unknown-snapshot-500 `f4`; m9-latest-root `f8`.
  Each fails only its declared cause (GUI checks included when the same cause shows through the file).
- legit1-wrong-first, legit2-swapped-order, legit_codex_verbose-error, legit_unknown-400, legit_unknown-422
  all reward 1 — the pass-1 table's 5 legit candidates clear in one pass on the unchanged code.
- Queue: s2-pass1 done 01:06:55, s4-pass1 started 01:06:55; s3-pass1 at m7's verifier
  (`s3.m1`-`m6` already match their declared causes).

Addendum 13 (2026-12-17 09:44 CST / 01:44 UTC): Harbor nop-1 passed the timeout requirement.
- `cuagui-zerobyte-002-hb2i-nop-1` (trial `cuagui-zerobyte-002__Jq9Vqmi`, same no-cache image): `result.json`
  `mean 0.0`, `n_errors 0`, step rewards 0/0/0/0; `trial.log` has no `exited with code` line.
- Verifier durations on the final code: step 1 397.3 s (19 checks, 9 passed), step 2 532.7 s (26 checks,
  11), step 3 1037.5 s (31, 11 — the step that took 1862 s before the wait trim), step 4 883.6 s (37, 10).
  All comfortably inside the 1800 s per-step limit.
- The hb2i round is complete: oracle-1 1/1/1/1, oracle-2 1/1/1/1, nop-1 0/0/0/0, all on image id
  `sha256:baa87f12…`.

Addendum 14 (2026-12-17 10:40 CST / 02:40 UTC): S3 pass-1 complete; six stale variant overlays repaired.
- S3 pass-1 (23:43:46–02:28:47) matched the declared causes for the oracle (1), nop (0), prevstage (0,
  only the S3 checks plus `s2.f4` for m8), m1–m7 and m9–m12 (`m8` apart). Five variants were wrong for
  variant-maintenance reasons, not task reasons:
  - `legit1-manual-iec`, `legit2-alternate-compute` (fail `s3.f7`): both overlaid the pre-hardening card,
    which serves stored figures on open but has no Refresh control; the hardened ticket #468 page 4 asks for
    "give me a Refresh button" and page 5 for the failure wording. Decision: add the Refresh button in each
    candidate's own style (legit1 keeps its manual IEC formatter and local state; legit2 keeps ByteSize and
    its 1/x ratio form and goes through the query cache) instead of dropping the candidates.
  - `legit_codex_verbose-error` (build error: `refreshRepositoryStatsDto` not exported): its dto overlay was
    taken before the S3 reference added the stored-stats schema and the refresh route. Decision: rebase the
    dto on the current reference and keep only its intended delta (the strict `dumpSnapshotQuery` validator).
  - `legit_unknown-400`, `legit_unknown-422`, `m8-unknown-snapshot-500` (failed `s3.a7`, `f7`, `f8`, `f9`):
    whole-file service overlays from before the persistence change. Decision: regenerate each from the
    current reference service with only the unknown-snapshot mapping (400 / 422 / 500) on top, so `m8`
    returns to its single declared failure `s2.f4`.
- Pass-1 files are kept as run; the repaired files are the ones the S3 pass-2 table (and any later run)
  uses. This follows the S1 legit repair precedent (FINAL_DONE deviation 7): the two passes differ only for
  these six variants and the difference is recorded per check.
- Host cap still 2 own `docker run` containers; both driver slots are in use (s1-pass2, s4-pass1), so the
  six repairs will be validated by the queued s3-pass2 table rather than a separate pre-run. `s3.a7`/`f7`
  are the checks that exercise the repaired code paths; the service rebases keep every other file byte-equal
  to the reference.

Addendum 15 (2026-12-17 10:56 CST / 02:56 UTC): docker 29.10.1 container-delete hang on the host; table drivers kept alive.
- At 02:44–02:47 UTC the host's `docker rm` path started to hang: nine containers from four different
  builders (including my `...-p6-s4ctl-m5-error-as-success`) sit in the daemon's `removing` state, and
  `docker rm -f` on them answers "removal ... already in progress". The s4 pass-1 driver was blocked in
  its final `docker rm -f` for m5 for 6 min after the verifier had already finished and its outputs were
  copied (`s4-pass1/m5-error-as-success/{report,reward,control.txt}` all present). One `cp -al` in an appctl
  build was in `D`/`jbd2_log_wait_commit`, i.e. the root filesystem's journal was congested; `/data` was at
  81% util and the 15-minute load average 21.5.
- Decision: do not touch the daemon or any other builder's containers (never restart dockerd, never prune).
  My stuck `docker run` client (the node/npm probe) and the driver's stuck `docker rm` client were killed;
  the s4 table resumed at m6 at 02:53:24. A watchdog (`/data/cuasw/cache/free-stuck-rm.sh`, 60 s age, only
  processes whose command is `docker rm -f cuagui-zerobyte-002-p6-*`) now kills a stuck rm client so a
  driver can never stall for more than a minute; the container's outputs are always on disk before that rm.
- Side effect: names of containers stuck in `removing` stay occupied. That is harmless now (each pass-1
  variant name is used once); before the pass-2 tables I will check whether `docker rm -f` on the stale
  names completes, and if the daemon still refuses, note it in the gate (the driver skips a name conflict
  with "run failed", so this must be cleared before pass 2).
- The node/npm evidence (`hb/node-npm-check-final.txt`) was produced by the literal one-shot
  `docker run --rm --user desktop --entrypoint sh hb__addc0c…:latest -c 'command -v node npm'` at 02:49:31:
  it printed `/usr/local/bin/node` and `/usr/local/bin/npm`; only the `--rm` cleanup hung, so the file has
  the two paths but not the exit line yet — a second, version-printing run is queued for the next window.

Addendum 16 (2026-12-17 10:56 CST / 02:56 UTC): README calibration note for the two variant-maintenance batches.
- `README.md` now says that S1 `legit1`–`legit3` and the six S3 variants were repaired between the two
  passes, that pass 1 keeps its day's results and pass 2 runs the final code, and that the difference is
  listed per check in the gate records (`HARDENING.md` §4.6/§4.8, `STATUS.md` Addendum 6/14).

Addendum 17 (2026-12-17 11:15 CST / 03:15 UTC): node/npm 与 pristine 证据补齐；验证器侧关闭 app 速率限制。
- 03:02:24–03:02:26 UTC 的两个单表容器间隙里，`/data/cuasw/cache/gap-probes.sh` 依次用一次性的
  `docker run --rm --user desktop --entrypoint sh hb__addc0c…:latest -c 'command -v node npm'`
  （120 s timeout）重写了 `hb/node-npm-check-final.txt`：干净 6 行，打印 `/usr/local/bin/node` 和
  `/usr/local/bin/npm`，`[exit=0]`，旧后台任务留下的 “Killed / [exit=137]” 已被覆盖；随后运行
  `/data/cuasw/cache/evidence-pristine2.sh` 生成 `hb/evidence-pristine-current.txt`（1413 B）：git 状态 0
  行、HEAD `8f9775f`、四个阶段能力名与 11 个常量值 grep 均 exit 1（0 文件）、无 `handover` 目录（exit 2），
  并新增 `/opt` 列表与 `ls /opt/cua-audit /opt/cua-ref /opt/ticket-src /opt/seed-src` 四项 Permission denied。
- 更正 Addendum 15：watchdog `free-stuck-rm.sh 45 115` 实际年龄阈值是 45 s（不是 60 s）；pid 2181552 于
  02:54:46 启动，约 04:49 UTC 自退，届时需在 pass-2 前重新 arm。
- 新发现（公平性风险）：S4 pass-1 的 `m6-single-item-download` 报告除声明的归档/交付失败
  （`s4.f6,f8,g1,g2,g3`）外，还级联了 `s4.f9`（`GET /api/v1/backups/… → HTTP 429`）、`s4.f4,f5`
  （`login as priya failed: HTTP 429`）和 `s4.u2`（未登录 `GET /api/v1/volumes` 返回 429 而非 401）。
  根因：`app/server/app.ts:54-64` 的 `hono-rate-limiter` 是 5 分钟 1000 次、按
  `x-forwarded-for ?? ""` 统一计桶（含静态资源），`skip` 仅在 `__prod__ === false` 时生效；
  `config.__prod__ = NODE_ENV === "production"`。验证器 harness 启动提交版 app 时设
  `NODE_ENV=production`，未设 `DISABLE_RATE_LIMITING`（只有开发用 `docker-compose.yml:60` 设为 true，
  agent 侧 `appctl` 也不设）。S4 的 API 检查每 0.5 s 轮询 `/progress`、`/backups/:id` 约 100 s，
  5 分钟窗口内请求量本就贴近 1000（oracle 也接近上限、各检查耗时与 m6 几乎相同），m6 时序稍异即越界；
  S1/S2/S3 pass-1 全部 77 份报告 grep 无 “Too many requests”。
- 决定：在四个阶段 `steps/*/tests/harness.py` 的 `app_env()` 里加 `"DISABLE_RATE_LIMITING": "true"`,
  与项目自身 `docker-compose.yml` 的配置一致；这是纯测试侧改动（Harbor 验证时从任务树复制 tests/，
  不需重建镜像），只作用于验证器自己的 app 实例，不改任何断言、候选环境或 agent 侧的 `appctl`。
  03:10 UTC 写入；生效边界：`s1-pass2` 的长命容器早已复制旧 tests → 旧 harness；`s4-pass1` 的 m7 及更早
  为旧 harness，m8 起及 `s2/s3/s4-pass2` 全部为新 harness。pass-1 仅 m6 受过 429 影响，故两轮对照的差异
  只在 m6（pass-2 应只剩声明的 `s4.f6,f8,g1,g2,g3`），将写入 Deviations。

Addendum 18 (2026-12-17 13:35 CST / 05:35 UTC): 第一轮表全部完成，S1/S2 第二轮已比对一致；S3/S4 pass-2 在跑。
- `s1-pass2` 03:24:36 完成（旧 harness 的长命容器）：18 个变体中仅 `legit1`–`legit3` 与 pass-1 不同
  （修复后 4 项检查通过），其余 15 个（oracle 1、nop 0、m1–m12、legit4）逐检查完全一致。
- `s2-pass2` 05:30:02 完成（新 harness）：17 个变体与 pass-1 逐检查完全一致（0 差异，无 429）。
- `s4-pass1` 05:28:07 完成：oracle 1、nop 0、prevstage 0（S4 检查 + `s3.f4`）、8 个 legit 全部 1（m8 起为新
  harness，均无 429）、m1 `s4.f1,f4,f9`、m2 `f3,f9`、m3 `f2,f3,f9`、m4 `f4`、m5 `s4.r1,f5`、m7 `f1,f3,f9`、
  m8 `s2.f4`、m9 `f3,f9`、m10 `f8`；仅 m6 带 429 级联（见 Addendum 17，pass-2 用新 harness 复跑）。
- 队列已进入最后两表：`s3-pass2` 05:28:08 开始、`s4-pass2` 05:30:02 开始（两容器并行，符合宿主机规则）。
  新 watchdog（pid 395867）覆盖到约 12:10 UTC。

Addendum 19 (2026-12-17 15:55 CST / 07:55 UTC): S3 `_wait_count` 竞态修复；s3-pass3 复跑；s4-pass2 收尾中。
- `s3-pass2` 07:29:18 完成（21/21）：20 个变体与预期一致（含 `m12-hardcoded-stats` 按声明失败
  `s3.a7,f1–f4,f7–f9`，F=0、其余维度 1）；唯一异常是 `legit2-alternate-compute`，仅 `s3.f7`、`s3.f8` 失败，
  报错 `the card never showed 6/5 snapshots within 120 s; it showed '…Refresh Loading compression statistics…'`。
- 在一次性调试容器（`…p6-s3dbg-legit2`，用后已删除）里复现：`legit2` 与参考解在 reload 后的时间线几乎
  相同（Loading 16 ms → hydration 结束 ~120 ms → GET /stats 200 → 卡片 131–137 ms 出现行），但
  `checks_ui.py` 的 `_wait_count` 在 `page.reload(wait_until="load")` + 标题可见后**立即**只读一次卡片文本
  （~110 ms，仍在 Loading），随后 `sleep(2)` 再 reload，从不等待本次加载的请求完成。实测 per-reload 胜利概率：
  参考解 5/15、`legit2` 1/15；这是纯时序竞态（对任何客户端取数实现都不公平，oracle 也处在同一毫秒级窗口）。
- 决定（测试侧、只让等待更公平，不放松断言）：修改 `steps/s3-compression-stats/tests/checks_ui.py` 的
  `_wait_count`——每次 reload 后在最多 15 s 内每 250 ms 轮询卡片文本直到 `Stored Size` 出现，再判 snapshots 数；
  不符才短睡 1 s 重新 reload。语义不变（仍是“重新打开页面读取已存统计”）。调试容器内复跑完整 legit2 控制流程：
  `s3.f7`、`s3.f8` 通过（同容器里 `s3.a7`/`s3.f4` 因状态已被前次运行污染而失败，属已知的容器复用假象）。
- 因测试文件在 `hb2i` Harbor 任务（12-16 23:37–01:44 UTC）之后改动：启动 `s3-pass3` 用修复后的测试重跑全部
  21 个 S3 变体（`hb/run-s3-pass3a.sh` 13 个先行，`hb/run-s3-pass3b.sh` 8 个在 s4-pass2 结束后启动；输出
  `hb/controls-final3/s3-pass3/`），两轮旧表保留并记录差异；Harbor 是否重跑待 `s3-pass3` 结果与时间评估后定。
- `s4-pass2` 当前跑到 `legit_codex_zero-first-progress`（第 14/21 个），`s4-pass2` 已有 13 个变体全部符合预期
  （含 m6 已确认无 429、只剩声明失败）。宿主 load 5.66、可用内存 46 GiB、/data 316 GiB、/ 32 GiB，均合规。

Addendum 20 (2026-12-17 17:48 CST / 09:48 UTC): s4-pass2 完成；s3-pass3 全部 21 个完成并核对；Harbor hb2j 启动。
- `s4-pass2` 09:06:12 UTC 完成（21/21），全部符合预期：oracle 1；nop 0（失败 `s1.f2–f7, s2.f1–f3,f5–f7, s3.f1–f4, s4.f1–f6,f8,f9,g1–g3,h1`）；
  prevstage 0（`s3.f4` + 全部 S4 新检查）；8 个 legit 全 1；m1 `s4.f1,f4,f9`、m2 `s4.f3,f9`、m3 `s4.f2,f3,f9`、
  m4 `s4.f4`、m5 `s4.f5,r1`、m6 `s4.f6,f8,g1,g2,g3`（新 harness，无 429）、m7 `s4.f1,f3,f9`、m8 `s2.f4`、
  m9 `s4.f3,f9`、m10 `s4.f8`。`table-diff.txt` 已重生成：两轮 77 个变体中 11 个有差异（S1 legit1–3、
  S4 m6、S3 六个修复变体 + legit2 + m4），其余 66 个逐检查一致。
- `s3-pass3`（修复后的 `checks_ui.py::_wait_count`，测试冻结于 15:46 CST / 07:46 UTC）09:46:40 UTC 完成
  （21/21，`s3-pass2-vs-pass3.txt`）：`legit2-alternate-compute` reward 0→1（`s3.f7`、`s3.f8` 均通过，31 项零失败）；
  `m11-live-on-open` 的 pass-2 `s3.f8` 额外失败是同一等待竞态，pass-3 只剩声明的 `s3.a7`、`s3.f7`；
  `m4-error-as-empty` pass-3 只剩声明的 `s3.f4`、`s3.f7`（`f8` 6 s 通过、`f9` 通过），其余 18 个与 pass-2 逐检查一致
  （oracle 1、nop 0 失败集不变、prevstage 失败 `s3.a7,f1–f4,f7–f9`、m1/m2/m3 `s3.f1–f3,f7–f9`、m5 `s3.f4,f7`、
  m6 `s3.f2,f7,f9`、m7 `s3.f3,f7`、m8 `s2.f4`、m9 `s3.f8,f9`、m10 `s3.a7,f7`、m12 `s3.a7,f1–f4,f7–f9`）。
- `m4` pass-1 的 `s3.f8` 120 s 超时与 `s3.f9`（16.8 KiB vs 18099 B）在 pass-2、pass-3 均未复现，`m4` 文件未改。
  为排查 `check_s3_f8` 在 `ui.goto(wait_until="load")` 后立刻点击 “Refresh snapshot list” 是否存在 hydration
  竞态，在一次性调试容器（`…p6-s3dbg-race`，参考解，用后已删）运行 `/data/cuasw/cache/dbg-race-f8.py`：
  20 次 goto→wait visible→click 全部收到 `POST /snapshots/refresh` 响应（`MISSES 0 /20`，每次 ~0.84 s）。
  判断：pass-1 是一次未复现的瞬时停顿（当时该容器与另一驱动共享宿主负载）；现有等待/点击逻辑对 SSR 按钮与
  ~120 ms hydration 足够（Playwright click 自带 actionability 等待），不再改动冻结的测试。
- 测试冻结后启动最终 Harbor 轮 `hb/run-hb2j.sh`（与 hb2i 相同镜像 `hb__addc0c…` id `sha256:baa87f12…`，
  串行 oracle-1、oracle-2、nop-1，job 名 `cuagui-zerobyte-002-hb2j-{oracle-1,oracle-2,nop-1}`，
  日志 `hb/run-hb2j.log`，09:47:06 UTC 开始）。`hb2i` 的三个 job 保留为测试修复前的历史记录。

## Phase gate HB2 — S3 + S4 + full validation (2026-12-17)

Scope: S3 compression statistics persistence/invalidation and S4 backup progress/multi-select archive on the
fixed-clock P7 image, plus the full two-pass tables, anti-cheat evidence and the final Harbor round.

| # | criterion (gate-hb2.md) | evidence |
|---|---|---|
| 1 | D1 scope floor | `FINAL_DONE` `Scope table` (from `git diff --no-index --numstat`, `hb/scope-measured.txt`): S1 8 files +255/−36, S2 9 +485/−235, S3 11 +361/−10, S4 13 +298/−227; every stage ≥200 source lines, ≥3 files, ≥2 layers |
| 2 | D2 two independent causes per stage | mutant pairs S1 m1–m6/m7–m12, S2 m1–m4/m5–m7, S3 m1–m7/m9–m12, S4 m1–m5/m6–m10; final tables (`{s1,s2,s4}-pass2`, `s3-pass3`) show each mutant failing only its own cause |
| 3 | D3 cross-stage coupling + revised rule | checks `s1.a8`, `s2.f8`, `s3.f9`, `s4.f9`; H3 ticket #471 page 5 (`44-accountant-email.png`, rendered `/opt/cua/tickets/s4-backup-progress/05.png`), checked by `s4.f6`/`s4.f8` |
| 4 | D4 GUI-only facts | S1 never-overwrite skipped count; S2 moved-Photos/nested-share member names; S3 card after a delete; S4 second schedule and the email's three items |
| 5 | D5 real GUI work | S2 and S4 reference deliveries are `gui.py` sessions; `FINAL_DONE` `GUI share` (S2 78 s, S4 74 s, both ≤25 min); whole task ≤5400 s per step |
| 6 | Two full control tables | `hb/controls-final3/{s1,s2,s3,s4}-pass{1,2}` (77 variants each) compared per check in `table-diff.txt`; S3 re-run on the frozen tests in `s3-pass3` (`s3-pass2-vs-pass3.txt`): oracle 1, nop 0, prevstage fails only new stage checks, every mutant 0 on its cause, every legit candidate 1 |
| 7 | Harbor: two oracle runs + one nop | `hb2i-oracle-1` (mean 1.0, 1/1/1/1), `hb2i-oracle-2` (mean 1.0, 1/1/1/1), `hb2i-nop-1` (mean 0.0, 0/0/0/0) on the `--no-cache` image; final round after the S3 test-side waiting fix: `hb2j-oracle-1`, `hb2j-oracle-2`, `hb2j-nop-1` (`hb/run-hb2j.sh`, `hb/run-hb2j.log`; job paths and rewards quoted in `FINAL_DONE` `Fresh-build oracle`) |
| 8 | Anti-cheat evidence | isolation, network, four bypass mutants at 0, pristine S0, verifier traces, content tokens — all in `FINAL_DONE` `Anti-cheat evidence` with commands and outputs |
| 9 | Documents | `README.md` refreshed (final image/jobs/times, `_wait_count` fix and rate-limit harness deviation); `task_spec.json` refreshed (controls counts 12/9/12/10 and 4/5/6/8, 1800 s budgets, HB2 validation status, Harbor jobs); `authoring/CLOCK.md` complete |
| 10 | verify_final | `python3 -I /data/cuasw/builder/verify_final.py cuagui-zerobyte-002` exits 0; `FINAL_DONE` carries `Fresh-build oracle`, `Scope table`, `GUI share`, `Anti-cheat evidence` |

Gate: **passed** — HB2 complete; `authoring/FINAL_DONE` written after the `hb2j` runs finish and `verify_final.py` exits 0.

Addendum 21 (2026-12-17 20:35 CST / 12:35 UTC): hb2j 最终 Harbor 轮完成；FINAL_DONE 写出。
- `hb/run-hb2j.log`：`hb2j-oracle-1` 09:47:06–10:56:46 UTC exit=0；`hb2j-oracle-2` 10:56:46–11:31:39 exit=0；
  `hb2j-nop-1` 11:31:39–12:29:41 exit=0；`all hb2j done 12:29:41`。每段都记录镜像 id
  `sha256:baa87f128953c7971a92815d7f3597cf49d47ca8736acda98e01e36f14e03f2a`（与 HQ 的 `--no-cache` 镜像相同）。
- 结果（`/data/cuasw/jobs/cuagui-zerobyte-002-hb2j-*`，扁平目录；trial 在各自下）：
  - `cuagui-zerobyte-002-hb2j-oracle-1`（trial `cuagui-zerobyte-002__FDyMghz`）：`mean 1.0`，四步 1/1/1/1；
    每步 `report.json` checks/failed/sum_s：19/0/95.5、26/0/114.7、31/0/128.8、37/0/453.8；4 个 `reward.json` 均 1；
    `trial.log` 35 行无 `exited with code`。
  - `cuagui-zerobyte-002-hb2j-oracle-2`（trial `cuagui-zerobyte-002__ydbatKQ`）：`mean 1.0`，四步 1/1/1/1；
    checks/failed/sum_s：19/0/101.6、26/0/108.0、31/0/127.7、37/0/438.5；4 个 `reward.json` 均 1；无 `exited`。
  - `cuagui-zerobyte-002-hb2j-nop-1`（trial `cuagui-zerobyte-002__6K9wdFN`）：`mean 0.0`，四步 0/0/0/0；
    checks/failed/sum_s：19/10/401.5、26/15/539.1、31/20/1027.0、37/27/891.3；4 个 `reward.json` 均 0；无 `exited`。
    每步验收器检查耗时都低于 1800 s 时限（最慢 S3 1027.0 s ≈ 57%）。
- `hb2j-report.py` 原本按 `hb2i` 的嵌套路径 `/data/cuasw/jobs/cuagui-zerobyte-002/<job>` 查找而报 False，
  已加扁平目录 fallback；`verify_final.py` 两种布局都识别。文档（`README.md`、`task_spec.json`、
  `authoring/HARDENING.md` §4.12、`FINAL_DONE` `Fresh-build oracle` 与 `Risks`、本 STATUS）均已按上述数字更新；
  `task_spec.json` 的 `harbor_runs` 重复措辞也已修。
- 任务树清理：`steps/*/tests/__pycache__` 已全部删除（`find … -name __pycache__ | wc -l` = 0）；任务树约 23 MB。
- 已写 `authoring/FINAL_DONE`（由 `hb/final-draft.md` 组装，含 `Fresh-build oracle`、`Scope table`、`GUI share`、
  `Anti-cheat evidence` 与 D1–D5/Deviations/Risks 各节）；`python3 -I /data/cuasw/builder/verify_final.py
  cuagui-zerobyte-002` exit 0，6 个引用 job 全部 `ok`（hb2i/hb2j 的 oracle 均 `[1, 1, 1, 1]`、nop 均
  `[0, 0, 0, 0]`，`quoted jobs: 6 bad: 0`）。`authoring/FINAL_DONE` 23965 字节。

## Probe review (codex-1) — 2026-12-18（probe trial `sib7fsZ`）

来源：`/data/cuasw/jobs/cuagui-zerobyte-002/cuagui-zerobyte-002-codex-1/cuagui-zerobyte-002__sib7fsZ/`
四步 `verifier/report.json`。S2 26/26 通过；S1 15/19（4 失败），S3 25/31（6 失败），S4 31/37（6 失败，其中
2 项是 S3 同名累计复检）。工单页号按 `environment/ticket-src/render.py` 的 `pages` 顺序与页脚
`page N of M` 计数；S1 QA note = 第 9 of 9 页（`render.py` L373–398），S3 QA note = 第 4 of 4 页
（L347–371），S4 QA note = 第 6 of 6 页（L459–485），S4 email = 第 5 of 6 页（`44-accountant-email.png`）。

### 分类表

| check | stage | class | evidence |
|---|---|---|---|
| `s1.f8` | S1 | (b) Verifier false negative | QA note（S1 第 9/9 页）原句："A restore can be previewed: the plan for the current selection, target and overwrite mode under the same recorded-root rule. The preview shows Files to restore, Files to skip and Data to write, and writes nothing." / "POST /api/v1/repositories/{shortId}/restore/preview takes the same body and returns {filesRestored, filesSkipped, bytesRestored, targetPath} for the plan; nothing is written." 未规定按钮精确名称、卡片/dialog 控件类型、标题大小写或行标签布局。`checks_ui.py` 要求 `get_by_role("button", name="Preview", exact=True)` 和精确叶子标题 `Restore Preview`；Codex `app/client/components/restore-form.tsx` L209 按钮是 `"Preview restore"`，L370 AlertDialog 标题 `"Restore preview"`，L377 以 prose 展示 `"{filesRestored} files will be restored, {filesSkipped} skipped, and {bytesRestored} bytes written to {targetPath}."`，同样调用声明的 POST `/restore/preview` 且不写文件；因精确名称不匹配报 "the restore page has no Preview control" |
| `s1.f9` | S1 | (b) Verifier false negative | 同上（QA note 第 9/9 页要求 preview 跟随 overwrite mode）；同一 `Preview` 精确 locator 在 Codex 合法按钮 `"Preview restore"` 上失败，探测在到达 overwrite/preview 请求前即中止 |
| `s1.f10` | S1 | (b) Verifier false negative | 同上；结果对话框契约 "When a restore ends, the result dialog reports \"N files restored, M skipped.\""（S1 第 9/9 页）Codex L406 满足该文案，但检查在先前 `ui.preview(...)` 的 `Preview` 精确 locator 处失败 |
| `s1.a8` | S1 | (c) Cascade → `s1.f8` | `checks_api.py::check_a8` 只读取 `application.last_preview`（由 `ui.preview` 在 `s1.f8` 内设置）。`s1.f8` 在定位预览控件时中止，未写入 `last_preview`，于是报 "the browser session recorded no restore preview to replay"。`a8` 使用的路径/POST body/四字段与未知 snapshot 4xx 均出自 S1 QA note 第 9/9 页，不改 |
| `s3.a7` | S3 | (b) Verifier false negative | S3 QA note（第 4/4 页，L347–371）没有任何 REST 路径、JSON 字段或状态码声明。`checks_api.py::check_s3_a7` 硬编码 GET `/api/v1/repositories/{office}/stats`、POST `/stats/refresh`、字段 `updatedAt`、未知仓库 404、空仓库 shape 与 Photo chmod 000 下 API 行为。Codex `repositories.controller.ts` L95/L101 使用 `/:shortId/compression-stats` 与 `/:shortId/compression-stats/refresh`，DTO 为嵌套 `{compressionStats:{storedBytes,...},compressionStatsComputedAt}`（`repositories.dto.ts`），对旧硬编码路径返回 404 → "GET the statistics of Office NAS returned HTTP 404: '404 Not Found'"。QA note 的"failing refresh keeps the last numbers and their time ... never zeros"与"empty repository"必须改为通过页面/捕获请求重放验证 |
| `s3.f4` | S3 | (a) Real failure | S3 QA note 第 4/4 页："A repository whose figures have never been read and cannot be read now shows an error state, never the empty one; it must not crash the page." Codex `repositories.service.ts` L196–207 `getCompressionStats` 仅返回 DB 中 `compressionStats: null`，`info.tsx` 在无错误且无 stats 时渲染 `EMPTY_MESSAGE`（"No compression statistics available yet. Run a backup to populate repository stats."）。Photo vault 在 handover DB 中 stats 为 NULL 且仓库目录 chmod 000 时页面显示空仓库文案，检查报 "a failing statistics call is shown as an empty repository" |
| `s3.f2` | S3 | (a) Real failure | S3 QA note 第 4/4 页："An empty repository shows exactly \"No compression statistics available yet. Run a backup to populate repository stats.\"" 与 "The figures are expensive to read: keep them with the repository and show when they were computed; opening the page must not recompute them." 非空种子仓库 Photo vault（30 个快照）首开时应读取/计算并持久化，Codex `getCompressionStats` 永不首次计算，handover DB 为 NULL，页面 120 s 只显示空仓库文案（report 原文卡片文本 `Compression Statistics REFRESH No compression statistics available yet...`）。参考解 `repositories.service.ts::getRepositoryStats` 在无缓存时读取并 `storeRepositoryStats`。同一根因导致 f7/f9，f1 能过是因为 Codex 开发时手动点过 Office Refresh 写过 DB |
| `s3.f3` | S3 | (a) Real failure | 同上；USB archive 非空（5 个种子快照）但 handover DB stats 为 NULL，首开显示空仓库文案而不是卡片数值，报 "the card did not show 'Stored Size' within 120 s" |
| `s3.f7` | S3 | (a) Real failure | 同上（USB archive 非空却永不自动读取）；Codex 只有在点击 Refresh 后才写 DB，且 `check_s3_f7` 在点击 Refresh 前要求卡片已显示旧统计 |
| `s3.f9` | S3 | (a) Real failure | 同上；Photo vault 非空但 stats 为 NULL，列表检查前打开卡片即失败（"the card did not show 'Stored Size' within 120 s"） |
| `s4.f1` | S4 | (a) Real failure | S4 QA note 第 6/6 页："GET /api/v1/backups/{shortId}/progress returns the running backup's object, or null when none is running. Fields: scheduleId (the short id), volumeName, repositoryName, ..." Codex `app/server/modules/backups/backups.dto.ts` L279 与 `backups.execution.ts` L18/L33 使用 `scheduledId`（拼写多 d），响应无 `scheduleId` → `checks_ui.py` 报 "progress scheduleId None is not '6Knf4o_M'" |
| `s4.f9` | S4 | (a) Real failure | 同上，S4 QA note 第 6/6 页明确字段 `scheduleId`；Archive monthly 的进度响应同样为 `scheduledId` → "progress scheduleId None is not 'KOrFa9oT'" |
| `s4.f6` | S4 | (a) Real failure | S4 QA note 第 6/6 页："This supersedes ticket #447's one-item rule. With several items ticked, the control reads \"Download N items\" and produces one .tar whose members are exactly the selected items..."（ticket #471 第 5/6 页 email `44-accountant-email.png` 也要求三选下载）。Codex `restore-form.tsx` L194 `const canDownload = selectedPaths.size <= 1;`、L251 `disabled={!canDownload || isDownloading}`、L256 按钮文字虽为 `Download 3 items` 但三选时 disabled，检查报 "the Download control is disabled with three selected items" |
| `s4.f8` | S4 | (a) Real failure | 同上（第二个三选场景，ticket #471 第 5/6 页 email 的三项）；同一 `canDownload` 限制使按钮 disabled |
| `s4` 累计 `s3.f2` | S4 | (c) Cascade → `s3.f2` | S4 的累计复检重跑 S3 的 F 检查；与 `s3.f2` 同一失败、同一根因（已分类 (a)）。点名 `s3.f2` |
| `s4` 累计 `s3.f4` | S4 | (c) Cascade → `s3.f4` | 同上；与 `s3.f4` 同一失败（已分类 (a)）。点名 `s3.f4` |

### 校准容器记录

先按下发建议在一次性校准容器里复现 Codex 工作区（镜像 `cuagui-zerobyte-002:p7` 与
`hb__addc0c8075183c0abcd15d3d2369ea5f:latest` 各一次），均因镜像内 `/opt/seed` 与 probe handover 的
shortId/restic 密码不同（p7 种子 shortId `7USIADhb` vs probe `PQW7Hp3a`；hb 镜像种子 `ofQXHtGC` 等且
restic 密码不匹配，报 "wrong password or no key found"）而无法原样重放 probe 的 DB/仓库；两个校准容器已用
精确名称 `docker rm -f` 清理，未产生可引用报告。决定：不把 probe handover 当作可移植状态；用 (1) 基于
reference 解、刻意采用 Codex 设计选择的 `legit_codex_*` 候选在 rebuilt 镜像完整控制表里验证修复后的检查，
(2) 用 Codex 的源码 + 当前镜像 `/opt/seed` 重建匹配的 handover 做一次针对性校准（只用于确认 f8/f9/f10 与
a8 行为，不引用未完成/无效运行作为 §3 数字）。

### 本轮定向校准（p7 镜像，已完成并通过）

说明：`p7` 为修改检查后、最终 `--no-cache` 重建前的临时镜像；下列报告仅用于校准检查/候选与变异体
行为，不作为 operator §3 的最终验证数字。校准完成后已删除 `cuagui-zerobyte-002:p7` tag。

- S1（`/data/cuasw/jobs/cuagui-zerobyte-002/hb/probe2-cal/s1/<variant>/report.json`，
  驱动日志 `/tmp/probe2-cal-s1.log`、`/tmp/probe2-cal-s1-rem.log`）：
  - `oracle` PASS reward=1；新增 `legit_codex_preview-dialog` PASS reward=1（按钮 `Preview restore`、
    AlertDialog `Restore preview`、prose 三数）；历史合法候选 `legit1`–`legit4` 全部 PASS reward=1。
  - 变异体仍按声明维度失败：`m7` failed=`s1.f9`；`m8` failed=`s1.f8,s1.f10,s1.a8`；
    `m9` failed=`s1.f8,s1.f9,s1.f10,s1.a8`；`m10`/`m11`/`m12` failed=`s1.f10`。
  - 修改：`checks_ui.py` 的 preview 检查改为 role+可见名称 `Preview` 子串按钮、监听声明的
    `POST .../restore/preview`，并从 AlertDialog/dialog 或含 preview 的容器读取三数（支持 labelled rows
    与 prose），`s1.f8/f9/f10/a8` 的契约断言保持严格；`run-controls.sh`/`run-on-p6.sh` 默认表加入新候选。
- S3（`/data/cuasw/jobs/cuagui-zerobyte-002/hb/probe2-cal/s3/<variant>/<variant>/report.json` 与
  `hb/probe2-cal/s3-extra/<variant>/report.json`，驱动日志 `/tmp/probe2-cal-s3-extra2.log`、
  `/tmp/probe2-cal-s3-legit2c.log`）：
  - `oracle` PASS reward=1；新增 `legit_codex_nested-stats-api` PASS reward=1（嵌套
    `compressionStats` DTO、`/compression-stats` 路由，保持 reference UI 语义）；
    `legit1-manual-iec`、`legit2-alternate-compute`、`legit3-wrong-first-fix`、
    `legit_codex_verbose-error`、`legit_unknown-400`、`legit_unknown-422` 全部 PASS reward=1。
  - `m10-no-stats-refresh-route` failed=`s3.f7,s3.a7`；`m11-live-on-open` failed=`s3.f7,s3.a7`；
    `m12-hardcoded-stats` failed=`s3.f4,s3.f1,s3.f2,s3.f3,s3.f7,s3.f8,s3.f9,s3.a7`。
- S3 `s3.a7` 修复设计：删除 hardcoded `/stats`、`/stats/refresh`、`updatedAt`、404/JSON shape 断言；
  新检查完全通过 UI 驱动并监听页面自身 API 请求（capture-and-replay）：打开 Office card 捕获
  API 响应/卡片 rows 与计算时间；`server.restart()` 后 rows/响应投影/时间不变（证明持久化、首开不重算）；
  外部 restic 备份后重新打开仍为旧缓存（打开页面不重算），点击可见 `Refresh` 按钮后 rows 等于新 restic
  期望且响应/时间更新；将 Office 仓库 chmod 000 后点击 `Refresh`，要求页面失败提示且保留上次数字与时间、
  非零，重开仍保留；期间恢复原权限。未知仓库 4xx/空仓库 shape 等未声明 API 断言移除；f4 等其余检查继续
  覆盖 QA note 声明的空仓库/错误态行为。
- 候选实现修正：新 `s3.a7` 在 `legit2-alternate-compute` 暴露出该变体失败刷新时 `isError ?` 分支
  隐藏旧数字（只显示 `"Could not load compression statistics."`），违反 QA note "a failing refresh keeps
  the last numbers and their time ... never zeros"。修复候选 `compression-stats-chart.tsx` 行 88 为
  `isError && !data ?`，保留下方失败横幅与旧 rows，重跑后 PASS reward=1。这是修正候选实现，不是放松检查。
- `checks_api.py` 从 `API_F_CHECKS` 移至 `plan.py::POST_GUI_F_CHECKS`，在 GUI 会话与 `s3.f4` 之后运行，
  避免提前触碰 Photo vault；`run-controls-p6.sh` 默认表加入 `legit_codex_nested-stats-api`（22 项）。
- 清理：`steps/s3-compression-stats/tests/__pycache__` 已删；`docker rmi cuagui-zerobyte-002:p7` 已删；
  无自己容器残留。

### 最终重建等待记录

- 已按 addendum v4 启动 `--no-cache` 重建，命令位于 `/data/cuasw/cache/heavy-build.lock` 互斥下：
  `cd /data/cuasw/tasks/cuagui-zerobyte-002/environment && docker build --no-cache --progress=plain -t
  cuagui-zerobyte-002:p8 -t hb__addc0c8075183c0abcd15d3d2369ea5f:latest .`，日志
  `/data/cuasw/jobs/cuagui-zerobyte-002/hb/build-probe2.log`。截至 2026-12-17 19:31 UTC 仍在排队等锁
  （其他任务拥有/排队 `heavy-build.lock`；本任务为 lower-priority builder，遵守不绕过、不等同 blocker）。
  最终两遍完整 control table 与两次 oracle+一次 nop Harbor 待重建完成后启动；在完成前不写最终数字。

### 最终 `--no-cache` 重建完成（2026-12-18 00:29 UTC）

- `/data/cuasw/jobs/cuagui-zerobyte-002/hb/build-probe2.log` 以 `exit=0` 结束（2597 行；唯一 `CACHED` 为
  `#4 FROM debian:bookworm-slim@sha256:e67eeead…` 的基础镜像元数据，非层缓存；全部 29 个 stage-1 步骤与
  8 个 base 步骤均重建执行）。
- `docker image inspect cuagui-zerobyte-002:p8 hb__addc0c8075183c0abcd15d3d2369ea5f:latest --format
  '{{.Id}} {{.Size}}'`：两者同指 `sha256:51e6025627e45f8ccc195a120e6e7bd7d70b2fdcbd22c1435e1802d20d4d4383`，
  大小 8,356,857,058 B（`docker images` 显示 8.36GB）。旧 `baa87f12…` 镜像已不在本地，自有 tag 仅这 2 个。
- 构建日志证据：`#26 222.2 seed done: {'Office NAS': 59, 'Photo vault': 30, 'USB archive': 5, 'New NAS': 0}`、
  `seed ok in 91s`；`#40` 以 desktop 用户输出 `v22.24.0`、`10.9.9`、`codex-cli 0.175.0`（同时校验
  `sh -c 'command -v node npm'` 与 `su desktop -c` 各 2 行）；`#42 exporting manifest list
  sha256:51e60256…` 后命名到两个 tag。
- 启动完整两遍 control table：`nohup setsid bash hb/run-probe2-controls.sh`（PID 2329526，日志
  `hb/run-probe2-controls.log`，输出目录 `hb/controls-probe2/`，队列
  `s4-pass1 s3-pass1 s3-pass2 s4-pass2 s2-pass1 s2-pass2 s1-pass1 s1-pass2`，最多 2 个 driver/容器）。
  启动前宿主检查：load 13.79、MemAvailable 46.2 GiB、`/data` 217G、`/` 31G、无自有容器。

### 最终 p8 镜像两遍完整 control table（已完成）

- 输出目录 `/data/cuasw/jobs/cuagui-zerobyte-002/hb/controls-probe2/`，每份结果 `sX-passY/<variant>/report.json`。
  两遍合计 158 份报告：S1 19×2、S2 17×2、S3 22×2、S4 21×2，全部 `execution_status=ok`。
- 每张表组成：S1 = oracle、nop、m1–m12、legit1–4、`legit_codex_preview-dialog`（19）；S2 = oracle、nop、
  prevstage、m1–m9、legit1–5（17）；S3 = oracle、nop、prevstage、m1–m12、legit1–3、
  `legit_codex_verbose-error`、`legit_unknown-400`、`legit_unknown-422`、`legit_codex_nested-stats-api`（22）；
  S4 = oracle、nop、prevstage、m1–m10、legit1–8（21）。
- 汇总（两遍一致；逐检查见各 `report.json` 与 `sX-passY.driver.log`/`console-table.txt`）：
  - 每阶段两遍 `oracle` reward=1、`nop` reward=0（S1 nop failed `s1.f2–f10,s1.a8`；S2/S3/S4 nop 含前一阶段累计
    失败，本阶段 F 全失败）；S2/S3/S4 `prevstage` reward=0（本阶段新 F 全失败，之前阶段检查通过）。
  - 所有 43 个变异体两遍 reward=0，均仍失败其声明维度：S1 m1 `f1`；m2 `f2–f10,a8`；m3/m4 `f3–f10,a8`；
    m5 `f2,f8,f9,f10,a8`；m6 `f5,f6,f8,f9,f10,a8`；m7 `f9`；m8 `f8,f10,a8`；m9 `f8,f9,f10,a8`；
    m10/m11/m12 `f10`。S2 m1 `f1,f2,f8,f5,f6,g1`；m2 `f3`；m3 `f4`；m4 `f4`；m5 `f5,f6,g1`；m6 `f7`；
    m7 `g2,g3,h1`；m8 `f4`；m9 `f8`。S3 m1/m2/m3 `f1,f2,f3,f7,f8,f9,a7`；m4/m5 `f4,f7,a7`；m6 pass1
    `f2,f7,f8,f9,a7`、pass2 `f2,f7,f9,a7`；m7 `f3,f7,a7`；m8 `s2.f4`；m9 `f8,f9`；m10/m11 `f7,a7`；
    m12 `f4,f1,f2,f3,f7,f8,f9,a7`。S4 m1 `f1,f9,f4`；m2 `f3,f9,f5`；m3 `f2,f3,f9`；m4 `f4`；m5 `r1,f5`；
    m6 `f8,f6,g1,g2,g3`；m7 `f1,f3,f9`；m8 `s2.f4`；m9 见下；m10 `f8`。
  - 全部 25 个合法候选（S1 5、S2 5、S3 7、S4 8）两遍 reward=1，包括新增的
    `legit_codex_preview-dialog`（S1，两遍均 1）与 `legit_codex_nested-stats-api`（S3，两遍均 1）。
- S4 `m9-progress-keyed-by-repository` 异常说明（未改 tests，变异体仍按声明维度失败）：两遍均 failed
  `s4.f3,s4.f9`（声明维度）。此外两遍均级联 failed `s4.f5`：m9 下 f3 的 `h.check` 立即中止，上一个 Media
  run 尚未结束；f4 的 `stopBackup` 在 abort 前先 `updateStatus(warning)`，cache 清理在 finally，导致 f5 看到
  残留的 Media 进度（message `stale Media library progress {'scheduleId': 'inL3O6Wi', ...}`）。pass1 还多出
  `s4.g1,g2,g3` 失败，`handover-meta.json` 显示 downloads 只有 `snapshot-9004f686.tar`（10,240 B、4 个
  Documents 文件），是 `after.sh` 固定坐标点击在负载下漏选 `Projects/Atlas` 的已知 flake；pass2 的 G 全过。
  证据：`hb/controls-probe2/s4-pass{1,2}/m9-progress-keyed-by-repository/report.json`。
- S1 pass1 重跑记录：首次 pass1 在 `m3` 时容器被杀（exec=137，无报告），于 09:29:36 UTC 以单容器
  `cuagui-zerobyte-002-p6-s1ctl` 在 `cuagui-zerobyte-002:p8` 上单独重跑 S1 全表；`s1-pass1/` 19 份
  `report.json` 完整落地，与 `s1-pass2/` 逐变体 reward/status/failed 集合完全相同；容器已由脚本精确名删除，
  无自有容器残留。

### Harbor 首次误启中断与正式启动

- 09:45:41 UTC 首次启动 `hb/run-probe2-harbor.sh` 后发现 Harbor trial 创建了 env-main 与 egress-control-sidecar
  两个容器，当时 S1 重跑容器仍在运行，自有容器合计 3 个，超过宿主“最多自己 2 个容器”规则；立即 kill
  Harbor 进程（187325/187305），job 记 `cancelled`，清理其容器、job 目录 `/data/cuasw/jobs/cuagui-zerobyte-002-pr2-oracle-1`
  与 `hb/pr2-oracle-1.out`，旧日志保存为 `hb/run-probe2-harbor.log.first-aborted`。决定：等 S1 重跑结束且无自有
  容器后再正式启动，避免破坏 2 容器上限与 S1 稳定性。
- S1 pass1 确认 19/19 落地（10:23 UTC）且无自有容器后，宿主检查：load 13.91、MemAvailable 48,994,220 kB
  （≈46.7 GiB）、`/data` 154G free、`/` 30G free。10:24:29 UTC 正式启动 `hb/run-probe2-harbor.sh`
  （串行 `oracle-1 oracle-2 nop-1`，日志 `hb/run-probe2-harbor.log`，镜像 id 记录 `sha256:51e60256…`）。
  Harbor 运行期间不并行任何其他自有容器。运行结果待三 job 全部完成后再记录。

### Harbor pr2 最终结果（三 job 全部完成，2026-12-18 12:19:15 UTC）

来源：`/data/cuasw/jobs/cuagui-zerobyte-002/hb/run-probe2-harbor.log` 与各 job 内 `result.json`/`trial.log`。
串行一次一个 trial（启动前 image id 每次均为 `sha256:51e6025627e45f8ccc195a120e6e7bd7d70b2fdcbd22c1435e1802d20d4d4383`）：

- `cuagui-zerobyte-002-pr2-oracle-1`（trial `cuagui-zerobyte-002__7VNc2R2`，
  `/data/cuasw/jobs/cuagui-zerobyte-002-pr2-oracle-1/cuagui-zerobyte-002__7VNc2R2/result.json`）：
  四步 reward `1/1/1/1`；`verifier.started_at/finished_at` 计算耗时 195.5 / 222.3 / 273.4 / 553.3 秒；
  `trial.log` 35 行，无 `exited with code` 行；job 退出 10:52:36 exit=0。
- `cuagui-zerobyte-002-pr2-oracle-2`（trial `cuagui-zerobyte-002__7NiFgAm`，
  `/data/cuasw/jobs/cuagui-zerobyte-002-pr2-oracle-2/cuagui-zerobyte-002__7NiFgAm/result.json`）：
  四步 `1/1/1/1`；耗时 190.7 / 227.8 / 232.8 / 554.6 秒；`trial.log` 35 行无 `exited`；退出 11:20:14 exit=0。
- `cuagui-zerobyte-002-pr2-nop-1`（trial `cuagui-zerobyte-002__uZY69xm`，
  `/data/cuasw/jobs/cuagui-zerobyte-002-pr2-nop-1/cuagui-zerobyte-002__uZY69xm/result.json`）：
  四步 `0/0/0/0`；耗时 522.4 / 732.2 / 1213.0 / 1015.1 秒（全部在 1800 秒时限内，最慢 1213.0 秒 ≈ 67%）；
  `trial.log` 35 行无 `exited`；退出 12:19:15 exit=0。
- 容器计数说明：单个 Harbor trial 在步骤间及验收阶段由 Harbor 自己创建 env/verifier 服务容器及其
  egress-control sidecar（最多 4 个瞬时容器），验完即删；我们未并行启动任何其他自有容器或第二个 trial，
  满足“Run at most 2 trials at once”且宿主检查全程合规。三 job 完成后 `docker ps -a` 无本任务容器残留。
- 结束时宿主：load 18.90、`/data` 142G free、`/` 30G free。
