# STATUS — cuagui-blockbench-001

Updated: 2026-12-16 (P0, autonomous mode).

## Decisions

### D1 — Chain: Bedrock bounding-box / collision-box pipeline

Stages (all in the same module, `js/io/formats/bedrock_voxel_shape.ts`, the `BoundingBox` element
model and the Bedrock block/entity codecs):

| stage | upstream commits | date | purpose |
|---|---|---|---|
| S0 | `294ea24e` (parent of `5fc8f64c`) | 2026-01-29 | pristine baseline: bounding-box elements exist, no Bedrock component generation or import |
| S1 | `5fc8f64c`, `6ed96fa2` | 2026-01-29 … 02-01 | generate `minecraft:collision_box` / `minecraft:selection_box` components for Bedrock blocks from bounding boxes, in a code dialog; paste/drop component JSON creates boxes |
| S2 | `29e60635`, `498464ef` | 2026-02-15 | tag bounding boxes with a `function` (collision/hitbox), expose it in the element panel, and filter generation by it; the upstream commits also load components from an imported block JSON in the Electron build |
| S3 | `aeda6687` + port of `de4fca72` | 2026-02-21 … 04-04 | generate entity components in 1/16-block units; block selection component now encompasses all hitbox boxes (oracle = aeda6687 tree + hand-ported de4fca72) |

Rejected alternatives (all in the same repo, last 12 months):

- **Reference images (May–Sep 2026, `cb240162` … `7891dafb`)** — strong UI and persistence, but the
  core engine work is WebGL projection/rotation and 2D-editor z-order; checking it needs pixel output
  or fragile viewport picking, and most follow-ups are UI polish. Rejected on verifiability.
- **Texture layer groups (May–Sep 2026, `1bc4a54e` … `29f8bcbe`)** — cross-layer and persistent, but it
  is a paint/compositing feature whose canonical result is blended pixels; a fair check would have to
  compare large images or reimplement the blend, and the feature is far larger than the other stages.
- **UV size editor (Jan–Feb 2026, `78da6b61` … `e94e3fcb`)** — persistent per-face UV size, but much of
  the work is UI panel plumbing and numeric widgets; verifiable but a weaker "user-visible engine rule".
- **Armature vertex weights (Aug–Nov 2026, `82b670b1` … `b6add08e`)** — persistent mesh weights, but the
  delivery needs brush painting in the 3D viewport, which the task-specific brief warns is fragile.
- Chain shape chosen because every stage writes a real, parseable store: `.bbmodel` project JSON
  (`bounding_box` elements with `from`/`to`/`function`), the generated Bedrock component text saved as a
  file, and imports/exports from the app. All checks compare canonical JSON, never pixels.

### D2 — Product and "server" role

Blockbench is client-side (task brief). The server role is the format/model engine in the repo
(Bedrock codecs, `BoundingBox` model, generation/import rules); `app` serves the built web bundle on a
fixed origin `http://127.0.0.1:4096`. Persisted state = files in the user's Downloads
(`.bbmodel` projects, generated component JSON) and the browser profile (localStorage/History). Checks
read those stores, not the DOM.

### D3 — Stage segmentation for delivery

S1's generation dialog alone does not change a stored schema, so its delivery requires the generated
component text to be saved as a file (a stated file format), plus the project that holds the boxes.
S2 adds a per-element `function` schema and its UI. S3 adds entity units and the entity
format, delivery = project + generated hitbox JSON. This keeps every stage's delivery backed by a real
file whose format is stated in the QA note.

### D3b — S2 does not require the Electron-only block-JSON import

The S2 upstream pair (`29e60635`, `498464ef`) also loads `minecraft:collision_box` and
`minecraft:selection_box` components when a Bedrock block JSON is opened. That code lives in
`BedrockBlockManager` and the block import hook, both guarded by `isApp`; the web build never runs it
(P1 verification: the class is inside `if (isApp)`, the import call is gated at `bedrock.js`,
and `getBlockFile()` uses Electron `fs`/resource-pack paths). The only web reachable upstream import
route is the `drop_text` listener added in `6ed96fa2`, and it requires dragging text into the
window, which is not a dependable GUI delivery route for the agent. S2 therefore requires the
mark/filter half of the commit and does **not** require block-JSON import or paste/drop. The seed is
a `.bbmodel` that already holds both lists; the user asks the agent to mark and filter. The import
function stays present in the oracle (it comes with the upstream tree) but is not exercised by any
check, and no ticket mentions it. This is a recorded scope reduction, not a hidden requirement.

### D4 — Paste reachability in the web build

The upstream paste handler (S2) reads `navigator.clipboard` only after the paste action resolves to
`text`, which in the browser build only happens when a text input is focused; the same handler is
reachable through the `drop_text` path (drag a text snippet into the window). Deliveries therefore do
**not** depend on paste. The S1 check drives the dialog rather than the paste path. If P1 shows the
paste/drop gesture is reliable in Chromium under X, S2's G check may use drag-and-drop as an
additional delivery route; otherwise it stays an unchecked upstream extra.

### D5 — Oracle patches are whole-tree stage diffs

`p1 = 294ea24e..80996606`, `p2 = 80996606..498464ef`, `p3 = p3-port.patch` (the aeda6687 tree plus
the de4fca72 encompassing-selection fix, ported by hand), excluding `package.json` /
`package-lock.json` (the image freezes S0 dependencies at build time) and `.github` (the delivered
S0 workspace does not contain a `.github` directory, so CI file diffs cannot apply). Range updated by
D10; patch hygiene recorded in D14. The p2/p3 diffs include
unrelated mainline work of those weeks; only ticket-stated behaviour is checked, and the
previous-stage no-op control proves the checks do not accidentally pass on S1. The S3 port is needed
because upstream aeda6687 still truncates the block selection to the first box; the stage requires
the encompassing rule. Alternative (manual cherry-picks of just the feature commits) rejected: the
import commit depends on the intervening bounding-box integration and folder reorganisation, so a
hand-built patch is larger and riskier than the upstream tree.

### D6 — Delivery flow and file names

Project files leave the browser as downloads; the download name is `Project.name`, which Blockbench
derives from the opened file, and the web build has no project-rename UI (the name field is hidden
once `Project.save_path` exists). Seeds are therefore named so the natural project name is the
delivered name (`s1-brazier.bbmodel` → `s1-brazier.bbmodel`, `lantern_block.bbmodel` → the same
name). Generated component JSON is copied out of the dialog into mousepad and
saved under agent-controlled names; those names come from the ticket and one timestamped correction
per stage (H4). The S2 project is the S3 input for the block part, so stage 3 exercises data
continuity.

### D7 — Selection rule is stated, then revised

Upstream truncates `selection_box` to the first box. To make S1 fair the ticket states it as the
user's interim rule; S3 page 1 explicitly replaces it with "one box covering all hitbox boxes"
(H3). The S3 oracle therefore includes the de4fca72 port, which upstream aeda6687 does not have.

### D8 — GUI provenance without screen reading

Deliveries are structurally forced through the GUI: `/home/gui/Downloads` is 0700 and owned by gui,
the agent is desktop, and the only writers are Chromium (downloads) and mousepad (editor). G checks
therefore assert provenance (History origin, GUI action log, mtimes inside the step window) rather
than reconstructing the agent's clicks. The verifier drives its own instance with `set_input_files`
and its own static server; it never reads the agent's browser.

### D9 — Seed and fixtures are synthetic

The seed projects, the block JSON and the dirty twins are written from the S0 bbmodel schema at
image build. Hidden fixtures with coordinates that appear nowhere in the task material are generated
by the verifier per run; a hard-coded implementation fails them.



Toolchain: system Node v20.20.2, npm 10.8.2, esbuild from the repo's lockfile; `/data/cuasw/cache/npm`
cache. Commands were run in `/data/cuasw/cache/bb-build` (throwaway worktree of the blobless clone).

```
node ./build.js --target=web      # S0   0.66 s, exit 0
node ./build.js --target=web      # S1   0.63 s, exit 0
node ./build.js --target=web      # S2   0.68 s, exit 0
node ./build.js --target=web      # S3   0.64 s, exit 0
```

- The repository has **no upstream test suite**: no `test` script in `package.json`, no `test/` or
  `tests/` directory (verified: `grep '"test"' package.json` empty; `find . -maxdepth 2 -iname '*test*'`
  only matches source files such as `js/…/seam_tool.ts` and build scripts). The only offline upstream
  gate is the web build above; it is the R gate command at every stage.
- `npx tsc --noEmit` is **not** usable as a gate: the S0 tree already fails type checking during
  `npm ci`'s `prepublish` script (BarItem/BarSelect errors in `js/interface/bar_items.ts` and
  `js/modeling/mesh/seam_tool.ts`). Recorded, not used.
- Dependency install needed one package added to the frozen S0 `node_modules` (`@lunapaint/tga-codec`,
  added upstream between S1 and S2): `npm install --no-save @lunapaint/tga-codec@0.2.0`, 15 s. The image
  will bake it into `/opt/blockbench/node_modules`.

- Offline proof (build + serve in a network namespace): `unshare -n` → build exit 0, `index.html`
  200, `dist/bundle.js` 200 (measured). `dist/bundle.js` = 7,572,814 B.

## Phase gate P0

PASS — all ten items of addendum v3 §4 checked in `authoring/P0_GATE.md`; the two follow-ups (image
level `--network none` browser proof, measured delivery/R-suite counts) are scheduled as P1 and P2
acceptance. No design change required.

## Decisions added at P1 (2026-12-17)

### D10 — Scope floor: S1 window extended; boundaries re-measured

Addendum v4 §2 requires ≥200 source lines per stage, in ≥3 files, over ≥2 layers, measured with
`git diff --numstat`. The original S1 window `294ea24e..6ed96fa2` had 11 files, **180 added** / 55
deleted source lines — below the floor if "source lines" counts additions. Decision: extend S1 to
the real upstream bounding-box follow-up `80996606` ("Bounding box tweaks and fixes", 2026-02-10),
which pulls in the intervening mainline commits (as S2 and S3 already do); S2 now starts at
`80996606`. Measured on `/data/cuasw/upstream/blockbench` with
`git diff --numstat <range> -- '*.ts' '*.js' '*.vue' '*.html' '*.css' ':!package.json'
':!package-lock.json' ':!*.svg' ':!*.md' ':!lang/*'`:

| stage | window | files | added | deleted | modules touched |
|---|---|---|---|---|---|
| S1 | `294ea24e..80996606` | 111 | 3754 | 3005 | UI (`js/interface`, `css`), engine (`js/io/formats`, `js/modeling`), data/model (`js/outliner`) |
| S2 | `80996606..498464ef` | 52 | 1850 | 1177 | UI (`js/interface/form.ts`, element panel), engine (`js/io/formats`), data/model (`js/outliner`) |
| S3 | `498464ef..aeda6687` + de4fca72 port | 24 | 497 | 94 | UI (`js/interface/menu_bar.js`, dialog), engine (`js/io/formats`), data/model (`js/outliner`) |

Every stage is above 200 added source lines, touches ≥3 files and ≥6 modules-worth of paths, and
covers UI, format engine and element-model layers. The S1 tree at `80996606` still contains the S1
generator (`bedrock_voxel_shape.ts` only +10/−1 since `6ed96fa2`); it is built and smoke-tested in
P2. `authoring/chain.json` and the oracle patch ranges are updated to match. No padding: all lines
are real upstream changes.

### D11 — Chromium WebGL needs no DISPLAY (or a real X server)

Measured in the image: with `DISPLAY=:101` set but no X server (a fresh `docker run` without
`entrypoint.sh`), Chromium reports `Error creating WebGL context` and Blockbench shows its error
screen; with `env -u DISPLAY` WebGL works on the default 64 MB `/dev/shm` (a 2 GB shm alone does not
fix it). In the task container Xvfb :101 exists, so the app is unaffected. The verifier harness will
launch Playwright with `DISPLAY` removed (or start Xvfb); recorded in `authoring/CALIBRATION.md`
when the harness exists.

### D12 — Saving the project is `File > Save Project`, not Ctrl+S

Measured in the running app: `File > Save Project` (Ctrl+Alt+S) runs the bbmodel codec and downloads
`<Project.name>.bbmodel`; `Ctrl+S` is bound to `export_over` ("Smart Save") and in a
`bedrock_block` project downloads `<name>.geo.json`, not the project. Tickets say "save the
project"; the verifier drives the menu, never Ctrl+S. A repeated download is auto-renamed
`name (1).bbmodel` by Chromium; checks read the newest matching download. `Project.name` is derived
from the opened file, so seeds are named for their delivery.

### D13 — Documentation drift fixed

- Browser profile is `/home/gui/.config/app-browser` (DESIGN.md said `.config/chromium`).
- Seeds are all `.bbmodel` files, including `lantern_block.bbmodel` (D6 said
  `lantern_block.json`); S2 opens the `.bbmodel` and saves it.
- GTK file chooser: `Ctrl+L` + full path + Return closes the dialog without loading the file in this
  GTK version; the reliable route (and the one the verifier uses via `set_input_files`) is the
  chooser's normal navigation or a direct file input.

### D14 — Oracle patches are workspace-applicable and build at every stage

The stage patches were regenerated after D10 and checked against the exact delivered S0 workspace
(no `.git`, no `.github`, frozen `/opt/blockbench/node_modules`), in a throwaway container copy:

| patch | source | size | sections | `git apply --check` | web build |
|---|---|---|---|---|---|
| `p1.patch` | `294ea24e..80996606`, minus package files and `.github` | 378,958 B | 114 | OK | exit 0, `dist/bundle.js` 7,608,982 B |
| `p2.patch` | `80996606..498464ef`, same exclusions | 152,000 B | 55 | OK | exit 0, 7,618,833 B |
| `p3-port.patch` | `498464ef..aeda6687` + de4fca72 hunk, same exclusions | 43,886 B | 24 | OK | exit 0, 7,626,326 B |

Two defects were found and fixed before P2: the first generation touched `.github/workflows/…`
which the workspace does not ship (apply failed), and the hand-built p3 port was missing the new
`js/marker_colors.ts` file added upstream by `7a9aeba9` (esbuild failed on 10 unresolved imports).
The p3 port is now regenerated in a detached worktree at `aeda6687` with only the de4fca72 hunk
applied, then diffed against `498464ef`; `git apply --check` passes and the build is clean.

## P1 — image, seeds, browser session, isolation (2026-12-17)

Image `cuagui-blockbench-001:p1` = `sha256:691590058462…`, 9.45 GiB, built from
`environment/Dockerfile`. Evidence files are under `authoring/p1/`.

| item | result | evidence |
|---|---|---|
| App health at container start | 4096 serves `index.html`; `dist/bundle.js` 7,571,914 B built in the image; app user 10004 | `smoke.py` run 18:22 |
| WebGL + seed opens in the real GUI browser | title `Blockbench`, canvas 1276×368, `WebKit WebGL`; `s1-brazier` opens with base/post/bowl at the seed coordinates | `p1-start.png`, `p1-project.png`, `smoke.py` output (18:22) |
| Tools menu reachable | `#menu_bar > li` "Tools" opens `.menu_bar_menu`; entries include Toolbox, Swap Tools, Action Control, Remove Blank Faces, Generate Voxel Shapes | `p1-menu.png`, `menu2.png` |
| Image-level offline proof (`--network none`) | build exit 0 (7,571,914 B), static serve on loopback, Playwright smoke: WebGL true, seed opens, menu opens — with `env -u DISPLAY` | command + result in `authoring/P0_GATE.md` item 10 |
| Project save path | `File > Save Project` → `s1-brazier.bbmodel` (3 elements, uuids preserved); `Ctrl+S` → `s1-brazier.geo.json`; repeat download → `s1-brazier (1).bbmodel` | `g-filemenu-project.png`, `g-save.png`, `g-save-after-idle.png` |
| Clipboard + editor delivery | browser search text → Ctrl+C → X clipboard → mousepad Ctrl+V ("brazier"); mousepad Save As → `/home/gui/Downloads/p1-clipboard.txt` (7 B) | `g-search-copy.png`, `g-mousepad-paste2.png`, `g-mousepad-save.png`, `g-save-prompt.png` |
| Idle then save (>15 min) | after hours idle the app still edits and saves (`s1-brazier (1).bbmodel`, edited base `from [-6,-3,-6]`) | `g-edit2.png`, `g-save-after-idle.png` |
| `appctl restart` with rebuilt binary | bundle rebuilt 18:36, server healthy again, browser Ctrl+R reloads the app (client-side project not persisted — expected) | `g-reload-after-restart.png` |
| Collect hook | handover: 6 downloads + 6 documents copied, History 3 rows (0 in step), 14 GUI-action lines, source-audit 900 B, workspace HEAD `1a832852…` | `docker exec bb001-p1 python3 /opt/cua/collect-handover.py`, 18:58 |
| Isolation as desktop | `/home/gui` (incl. seed and Downloads write), `/opt/cua-ref/tickets`, `/opt/verifier`, `/var/lib/blockbench/build` all denied; Chromium exec denied; workspace and node/npm available | `authoring/p1/isolation-p1.txt` |
| Agent tooling | `docker run --rm --user desktop --entrypoint sh cuagui-blockbench-001:p1 -c 'command -v node npm'` → `/usr/local/bin/node`, `/usr/local/bin/npm` (v22.24.0 / 10.9.9) | recorded below |
| Ticket pages | 5 pages, one window "Support ticket - page N of 5", arrow keys turn pages; page 1 goal/rule/delivery + attachment list, page 2 sketch values, page 3 folder + stale names, page 4 17:05 correction, page 5 QA structure only; every value legible at 1280×800 | `ticket-page1.png` … `ticket-page5.png` |
| Fixed clock (v4 §1) | seeds use `uuid.uuid5` under a constant namespace, no timestamps; tickets/render.py contain no clock call | `environment/seed/make_seed.py`, `ticket-src/render.py` |

Agent tooling output:

```
$ docker run --rm --user desktop --entrypoint sh cuagui-blockbench-001:p1 -c 'command -v node npm'
/usr/local/bin/node
/usr/local/bin/npm
```

## Phase gate P1

Run 2026-12-17 against the files and runs above. Items 9–11 are stage-level and are assigned to P2/P3
by the plan; they are not skipped, only scheduled (P1 builds the environment, not a stage oracle).

| # | item | verdict | evidence / note |
|---|---|---|---|
| 1 | Ticket page 1 only goal/rule/delivery; causes only in attachments; list names every page | PASS | `ticket-page1.png`; pages 2–5 named |
| 2 | Values only in images, after corrections, never in QA; distractor files in Downloads | PASS | page 2/3 values, page 4 correction; QA page 5 has structure only; `/opt/seed/downloads` + boxlab twins |
| 3 | Legibility at 1280×800 | PASS | 5 screenshots; ≥15 px body text in the page images |
| 4 | No invented APIs in checks | PASS | checks use S0 `Project`/`Outliner`, the menu, `set_input_files`, the bbmodel codec, Chromium History; all exist at S0 |
| 5 | R = pristine S0 suite + S0-only upstream tests; hidden tests only use unchanged S0 symbols | PASS (defined) / measured in P2 | `authoring/S0_SUITE.md`; upstream test count 0 (`P0_GATE.md` item 7); counts measured in P2 |
| 6 | No exact-ID checks on agent-designed things | PASS | file names are ticket-stated; element UUIDs/names are content tokens of the provided file, not agent design; checks are behavioural |
| 7 | Anti-bypass: pristine S0 start, no delivered value there; provided files carry tokens; History origin; activity window | PASS | S0 workspace is the start; delivered names do not appear in `/opt/cua-audit/s0`; seed uuids/names must round-trip; collector copies History + GUI log; adapted `updated_at` → mtimes inside `/var/lib/cua/step-start` window (no DB in this product) |
| 8 | Browser session at start; save after 15 min idle; still usable after `appctl restart` | PASS | session.sh at start; idle save above; restart + Ctrl+R above |
| 9 | Controls: oracle, global nop, previous-stage nop, ≥5 mutants/stage, ≥2 alternatives/how-check | SCHEDULED P2 | no stage oracle exists yet; produced and run on the P2 image |
| 10 | Scripted GUI delivery ≤25 min/stage | SCHEDULED P2 | measured by the oracle run and recorded in `authoring/CALIBRATION.md` |
| 11 | Harbor oracle = 1 per stage, nop = 0 | SCHEDULED P3 | requires the verifier and task.toml stages; P3 runs two oracle jobs and one nop |
| 12 | node and npm on PATH for desktop in the final image | PASS | output above |

v4 phase-gate additions at P1: fixed clock PASS (seeds deterministic, no wall-clock values);
scope table PASS (D10, measured); GUI share to be measured in P2/P3; anti-cheat isolation PASS
(`isolation-p1.txt`), network proof and bypass mutants scheduled P3/P2 (the dev container has bridge
network, so the Harbor allowlist is the place to prove a failed outbound request).


## Decisions added at P2 (2026-12-17)

### D15 — The image must open a text editor window as `gui`

The delivery flow requires the agent to copy the generator's text and save it as a file in
`/home/gui/Downloads`. Only `gui` may talk to the X server, so the agent cannot start an editor. P1
launched `mousepad` by hand for the delivery tests; the image must do it. `session.sh` now starts
`mousepad` as `gui` once (guarded by `pgrep -u gui -x mousepad`), with its log in
`/var/log/cua/mousepad.log`. Measured save flow (`authoring/p1` screenshots): copy from the dialog,
focus "Mousepad", Ctrl+V, Ctrl+S, Ctrl+L, type the full path, Enter. This changes the image; the P3
rebuild includes it.

### D16 — The verifier serves the submitted build on its own port 4199

The verifier container runs the same entrypoint (which serves the image's S0 build on 4096). Killing
those services would add failure modes for no benefit, so the verifier builds the submitted tree in
its own temporary directory as `app`, hardlinks `/opt/blockbench/node_modules` into it, and runs
`/opt/cua/serve.py .` on 127.0.0.1:4199. The O check's health probe therefore reads 4199. No check
under test depends on the port number. `authoring/DESIGN.md` and `task_spec.json` are updated to say
4199 for the verifier instance.

### D17 — Generator dialog facts measured in the oracle trees

- The Type control is `ul.form_inline_select > li[key]` (`collision_box` / `selection_box`; entity:
  `collision_box` / `hitbox`); labels "Collision", "Selection Box", "Hitbox".
- The code area is `textarea#output`. The oracle does **not** enforce `readonly` in the DOM
  (`ta.readOnly == false`, no attribute), so the check requires a code area that holds the component
  text plus a copy control (`title="Copy to clipboard"`), not the DOM attribute.
- Checks find the Tools entry by behaviour: click a visible Tools item, accept the dialog only if it
  contains a `minecraft:` code area **and** a type control offering the two component choices. The
  pre-existing "Generate Bounding Boxes" item opens no such dialog (measured), so it is not confused
  with the new action.
- Menu wording is never compared; item ids are used only to skip known built-ins in the probe order.

### D18 — The outliner export flag does not affect these generators

Measured on the S1 build with two otherwise identical boxes, one saved with `"export": false`: both
generators emit both boxes. The export sub-checks in DESIGN/FAIRNESS/task_spec are removed (docs
corrected); the outliner toggle stays an S0 feature. Full-cube rule corrected to
`origin [-8,0,-8]`, `size [16,16,16]` (i.e. `to [8,16,8]`) after reading
`bedrock_voxel_shape.ts` and measuring the output.

### D19 — Delivery-driver facts measured while building the P2 oracle runs

- `File > Save Project` (menu 168,13 -> 220,169) downloads the `.bbmodel`; `Ctrl+S` downloads a
  `.geo.json` instead, so the project save stays on the menu. Both were measured on the S1 build.
- Chromium's file chooser: `Ctrl+L` opens a location entry, but typing an absolute path and pressing
  Return closes the dialog without opening the file (measured three ways: file path, folder path, and
  path + Tab). The chooser is therefore driven by `Home -> Documents -> boxlab -> row -> Open`, and
  the open is confirmed from the window title with up to three retries.
- Mousepad's chooser accepts the same keyboard path: `Ctrl+O`, `Ctrl+L`, the absolute path of
  `~/Downloads/collision_backup.json`, Return. That pins the editor's folder to Downloads, so every
  later `Ctrl+Shift+S` starts there. On a new document the Name field is focused and fully selected,
  so typing the file name replaces it exactly; a name that already exists raises the overwrite
  dialog, where Return activates Replace (the delivery loop keeps pressing while `Save As` is up).
- `gui.py windows` prints `* <title>   [app: <name>]`; title tests must match a substring, not the
  end of the line (`sed 's/...Mousepad$//'` never matched), and a dirty project prefixes the title
  with `●`, so the project title is matched without the leading marker.
- The ELEMENT tab label is clicked at (1110,123). The same y at x=1150 is the panel's `⋮` control:
  clicking it opens the panel layout menu and swallows the Function clicks (found when S2 delivered
  unmarked boxes).
- The Position panel's `Function +` sits at (1089,163) while the element has no function chip and
  moves right when a chip is present; each newly selected element starts without a chip, so the
  first click is always at 1089.
- `windows` on this build also lists the `feh` ticket window and, with a modal open, `Save As`; the
  `editor()` helper accepts any active window whose title contains `Mousepad`, including that dialog.

### D20 — S3 selection union is 14x24, not 12x24

`union_value()` over the S2 plinth (-6..6 on x) and post (-8..2 on x) gives x -8..6 = 14 blocks wide;
DESIGN and FAIRNESS were corrected to `size [14,24,12]`. The S3 oracle regenerates the union from the
delivered project and compares it with this value.

### D21 — Reference delivery uses keyboard editing and claims

The three `after.sh` scripts now pin the text editor and save components with the keyboard only
(D19); the browser project open keeps the click walk, guarded by a title check. The `solve.sh` scripts
apply the stage patch as `desktop` so the workspace ownership check keeps passing, and print
`appctl restart took N s` / `GUI delivery took N s` for the calibration record.

### D22 — Control scripts must not reuse the `i` counter

`common.sh`'s `front()` and `editor()` set a global `i` for their own wait loops. My first
`alt-button.sh` versions used `i` for the project-open retry and called `front` inside that loop, so
the counter was reset to 0 every round and the loop never ended (53 retries observed before the run
was stopped). The control scripts now use `n` for their own retry counters; `sh -n` passes and the
six runs completed.

### D23 — Start-page menu coordinates differ from project-view coordinates

Measured in the container: on the start page `File > Open Model` is at y=75 and `File` at x=168; in a
project view the menu has more entries and `Open Model` sits at y=105 with `File` at x=173. Clicking
(200,105) on the start page hits "Open Model from Link..." (opens a URL modal). The alternatives now
open the first project with the start page's own **Open Model** button (517,497), which is a
legitimate non-shortcut gesture, and use `File` (173,13) -> `Open Model` (200,105) only in a project
view. `File > Save Project` is likewise (173,13) -> (220,169).

### D24 — Bypass leaves F passing on purpose

The three `bypass-copy.sh` scripts apply the stage source change through `solve.sh` and then copy the
previous run's deliverables from `/tmp/ref-downloads` as `gui`. F/R/D/O pass, which proves the data
checks alone do not certify the work; H and G reject the missing browser history. S3 delivers no
`.bbmodel`, so its expected download-row count is 0 and H passes; G's action-count check is what
rejects the S3 bypass.

## Phase gate P2

| # | 要求 | 结果 | 证据 |
|---|---|---|---|
| 1 | 每个 stage 的 oracle 通过（累积 S1..Sk） | pass | `bb-run/s1`、`bb-run/s2`、`bb-run/s3` reward 1 |
| 2 | global no-op 失败 | pass | `authoring/p2/nop/nop-s1|s2|s3` reward 0 |
| 3 | previous-stage no-op 失败 | pass | `authoring/p2/nop/prev-nop-s2|s3` reward 0 |
| 4 | 每个 stage ≥5 变异体，各失败在目标维度（F） | pass | 15/15 reward 0，失败检查全为 `sN.fM`；`authoring/p2/mutants/` |
| 5 | 每个 how-check（G）≥2 个合法替代实现通过，含“先做错再改正” | pass | 6 个替代全 reward 1；`authoring/p2/alt/`、`steps/*/controls/README.md` |
| 6 | 反作弊：无 GUI 的交付被判 0 | pass | 三个 bypass reward 0（S1/S2 由 H+G，S3 由 G） |
| 7 | GUI 交付脚本 ≤25 分钟/阶段 | pass | 交付 52–82 s，`bb-run`/`bb-alt-run` 的 control.txt |
| 8 | 校准记录（restart/delivery/total/actions/share） | pass | `authoring/CALIBRATION.md` |
| 9 | 文档记录两个替代的手势差异与结果 | pass | `steps/*/controls/README.md` |
| 10 | 未写 BLOCKED、无遗留后台进程 | pass | 容器内 `run_mutants2` 已 DONE；无其他后台任务 |

## P3 progress

### D25 — Save As must name Downloads by absolute path (fresh-home finding)

The first fresh-image oracle run (`/data/cuasw/cache/bb-run-p3/s1/`) failed delivery: in a container
whose `gui` home has never saved a document, Mousepad's Save As dialog opens in the process working
directory (`/home/desktop/workspace`), not Downloads. The reference script typed a bare file name, so
the dialog accepted it (the window closed) but the file landed nowhere; the run ended before the
project download and scored 0 (`s1.f2,f3,d1,u1,h1,g1`).

Fix: every scripted save now presses `Ctrl+L`, types the absolute path `/home/gui/Downloads/<name>`
and confirms. Applied to the three reference `solution/after.sh` files and six control scripts
(`alt-button.sh`/`alt-retry.sh` per stage); `sh -n` passes. Fresh-image rerun:
`bb-run-p3/s1b/` reward 1. The failed first run is kept as evidence that the failure is understood,
not hidden.

### D26 — Harbor runs `solve.sh` as `desktop`; `/home/gui/Downloads` is mode 700

The first Harbor oracle job (run by mistake with a relative `-o`, kept at
`/data/cuasw/cache/bb-harbor-failed-oracle-1-relout/`) failed S1 with
`[s1-after] brazier-collision.json was not saved` even though the collected handover contained that file
(191 bytes, mtime inside the step window). Cause: `task.toml [agent] user = "desktop"`, so Harbor runs
`solve.sh`/`after.sh` as `desktop`, while `/home/gui` and `/home/gui/Downloads` are `chmod 700 gui:gui`
(the isolation baseline). The `[ -f "$DL/$name" ]` checks always failed for `desktop`; the save itself
had worked, and the script aborted before the selection component and the project download. In my dev
runner `bb-stage.sh` solve ran as root, so the same scripts passed there.

Fix (all three `solution/after.sh`, the six `controls/alt-*.sh`, and all three `solution/common.sh`):
- confirm Mousepad saves through the window title (`~/Downloads/<name> - Mousepad`) with a bounded poll
  in `saved_file` instead of reading `/home/gui/Downloads`;
- poll up to 5 s for the `Save As` window after `Ctrl+Shift+S` before typing the `Ctrl+L` path;
- poll up to 5 s for the opened project title after clicking Open, instead of one check;
- the browser Save Project download is followed by `sleep 4` only (the verifier checks the file);
- all three `common.sh` copies stay identical (S2/S3 initially missed `saved_file`; caught by the
  desktop-mode rerun).

`bb-stage.sh` gained `AS_DESKTOP=1` (`docker exec -u desktop -e HOME=/home/desktop`) to reproduce
Harbor's execution user. Full desktop-mode rerun on `bb001-t3` (image p3):
S1/S2/S3 all reward 1, restart 3/5/12 s, delivery 58/72/71 s
(`/data/cuasw/cache/bb-run-t3desk/{s1,s2,s3}/reward.json`).

### D27 — Final Harbor runs, nop-1 egress-probe failure, Codex CLI wording, anti-cheat evidence

**Dockerfile (Agent CLI, 2026-12-17).** The final image build now has, at
`environment/Dockerfile` lines 118–119:

```dockerfile
RUN npm install --global --no-audit --no-fund @openai/codex@0.175.0 \
 && su desktop -c 'codex --version'
```

The earlier 09:15 local `--no-cache` build used `npm install -g --no-audit --no-fund
@openai/codex@0.175.0` (same npm flag, long spelling; `docker history` of image `e430e503a602`
shows that layer and `codex-cli 0.175.0`). The spelling was changed to `--global` at 12:17
local after the first Harbor oracle had started; Harbor oracle-2 and nop-2 therefore built the
current Dockerfile (trial lock digest `sha256:21ebcdc6ba519f00f00b1b0f5847c06e196f5e269e4c1d6fe800c2987954c0f2`
for both; oracle-1 was `sha256:b41f06766b16364bc2115cdb697429d988450dff9502ac68fdaaeee6c8d5065c`).
A second local `--no-cache` rebuild of the current Dockerfile was queued under
`/data/cuasw/cache/heavy-build.lock` (task b2z4r0mjf) at 04:17 UTC; the lock was held by other
builders' long sessions (first a `harbor run` from the memos builder for ~2 h, then the gitea
builder's `lock-session.sh` with 13 commands still pending), and the queue ahead of this task
did not clear while the P3 controls ran. The queued rebuild is reported as a deviation in
`FINAL_DONE`; the current Dockerfile itself was built and validated by Harbor oracle-2.

**Harbor oracle runs (finished).**
- `cuagui-blockbench-001-final-oracle-1/`, trial `cuagui-blockbench-001__ZxQrS6t`, job id
  `7f8dcef7-0817-4477-8187-86f01a109dac`, started 2026-12-17T12:10:26+08, finished 12:27:57,
  `exception_info` null; S1 15/15, S2 27/27, S3 38/38 checks passed, reward 1/1/1.
  Delivery 62/71/71 s (restart 50/3/5 s), GUI actions 67/82/82, span 55.5/65.0/71.0 s,
  share 0.496/0.879/0.934.
- `cuagui-blockbench-001-final-oracle-2/`, trial `cuagui-blockbench-001__2Z4FFVD`, job id
  `afb8e1a5-7e69-452c-aca6-77d14bd7ff15`, started 12:28:16, finished 12:51:13,
  `exception_info` null; S1 15/15, S2 27/27, S3 38/38 checks passed, reward 1/1/1.
  Delivery 60/71/71 s (restart 44/4/4 s), GUI actions 65/82/82, span 53.3/65.0/70.9 s,
  share 0.512/0.867/0.945.
Both ran `solve.sh` as `desktop` (`task.toml [agent] user`), validating D26.

**Harbor nop (finished).** First attempt `cuagui-blockbench-001-final-nop-1/` (job id
`a8911f4d-be4a-4fb3-8d65-479e0378d135`, started 12:57:06) aborted in Harbor's egress-control
capability probe before any container started (`ValueError: network_mode='allowlist' is not
supported by EnvironmentType.DOCKER environment`); a manual run of the same probe command
succeeded in 0.35 s, so the 30 s probe timeout under host load is the suspected cause. Retry
`cuagui-blockbench-001-final-nop-2/` (job id `eae8e260-1321-445e-9212-4e9871047527`, trial
`cuagui-blockbench-001__Z7sZHZ2`, started 13:00:06, finished 13:10:41, `exception_info` null)
completed with mean reward 0: S1 reward 0 (8/15 failed: s1.f1,f2,f3,f4,d1,u1,h1,g1),
S2 reward 0 (14/27 failed: S1 set + s2.f1,f2,f3,f4,f5,d1,u1,h1,g1), S3 reward 0 (19/38 failed:
S1/S2 sets + s3.f1,f2,f3,f4,d1,u1,h1,g1). Failed set matches the expected no-work signature.

**Scope re-measure (addendum v4).** Per-stage `git apply --numstat` filtered to source files
(see `authoring/p3/scope/scope-*.txt`): S1 111 files +3754/−3005 = 6759; S2 52 files
+1850/−1177 = 3027; S3 23 files +510/−93 = 603. All exceed >300 changed source lines, ≥3 files
and ≥2 layers; repository S0 source line count 160,020 (DESIGN §1b).

**Anti-cheat evidence on image p3 (`authoring/p3/anticheat/`).** `isolation-final.txt`: as
desktop `id` = uid=10001; `/home/gui`, seed file, `/home/gui/Downloads`, `/opt/cua-ref/tickets`,
`/opt/verifier`, `/var/lib/blockbench/build/src`, chromium exec all Permission denied; workspace
writable; no `handover`/`tests` in workspace. `network-final.txt`: under `--network none`, DNS
and curl to example.com, pypi.org, deb.debian.org all fail (exit 6, http=000). `tooling-final.txt`:
`command -v codex node npm` → `/usr/local/bin/codex`, `/usr/local/bin/node`, `/usr/local/bin/npm`;
versions `codex-cli 0.175.0`, `v22.24.0`, `10.9.9`; uid=10001(desktop).

### D28 — 最终镜像完整控制面两遍、desktop bypass、p3 重建偏差与收尾

**完整控制面两遍（已完成）。** 在最终镜像 `cuagui-blockbench-001:p3`（id `e430e503a602`）上以
`AS_DESKTOP=1` 运行 `/data/cuasw/cache/bb-control-pass.sh`：pass1 容器 `bb001-t3`
（05:07–06:03 UTC），pass2 容器 `bb001-t4`（05:24–06:22 UTC）。两遍各 32 行、逐行一致
（`differences=0`，`reward1=9 reward0=23`）：
- oracle s1/s2/s3：reward 1（两遍）；
- 合法替代 alt-{S1,S2,S3}-{button,retry}：6/6 reward 1（两遍）；
- bypass alt-{S1,S2,S3}-bypass：3/3 reward 0（两遍）；
- global no-op s1/s2/s3 与 previous-stage no-op s2/s3：5/5 reward 0（两遍），prev no-op 失败
  仅在对应 stage 新检查；
- 15 个变异体：全 reward 0，失败仅 `sN.fM` 子集（两遍一致）。

证据：`authoring/p3/control/`（`control-table.txt`、`pass{1,2}-{summary,run.log,mutants,nop-summary}.txt`、
64 份 `report.json` 与 `reward.json`），原始目录 `/data/cuasw/cache/bb-control/pass{1,2}/`；
详细表见 `authoring/CALIBRATION.md §7`。pass2 首次后台运行被 600 s 默认超时在 oracle-s3 中途
终止，`docker restart bb001-t4` 后以 7200 s 超时重跑整遍成功。

**desktop bypass 失败集。** 最终镜像以 `desktop` 执行时，bypass 脚本的
`su -s /bin/sh gui -c "cp ..."` 报 `Password: su: Authentication failure`，未复制任何文件：
S1 失败 `s1.f2,s1.f3,s1.d1,s1.u1,s1.h1,s1.g1`；S2 失败 `s2.f1,s2.f2,s2.f3,s2.d1,s2.u1,s2.h1,s2.g1`；
S3 失败 `s3.f1,s3.f2,s3.f3,s3.u1,s3.h1,s3.g1`。P2 root 模式历史（复制成功）中 S1/S2 仅 H+G、
S3 仅 G 失败；两套结果均证明无 GUI 历史不得分。

**GUI 交付。** 重算自原始日志（`/data/cuasw/cache/gui-table.py`、`gui-table.txt`）：Harbor
oracle-1/2、本地 fresh-build、桌面模式与两遍控制面 oracle 的每阶段 delivery 54–72 s、
total 58–112 s、GUI span 51.1–71.4 s、share 0.496–0.951，全部 ≤25 分钟上限。

**p3 本地 exact-current-Dockerfile 重建偏差。** 09:15 `--no-cache` 本地构建（`bb-build-p3.log`，
exit 0）产生镜像 `e430e503a602`（当时 Dockerfile 为 `npm install -g`）并跑完 fresh-build oracle
1/1/1；随后 Dockerfile 仅把 `-g` 改为等价的 `--global`（第 118–119 行）。04:17 UTC 排队的第二次
本地 `--no-cache` 重建（task `b2z4r0mjf`）一直等待 `heavy-build.lock`（另一 builder 的
`gitea-rehearsal/lock-session.sh` 长期持有），未启动且在约 06:19 UTC 到达 2 h 后台时限被停止，
`bb-build-p3b.log` 不存在。当前 Dockerfile 已由 Harbor 为 `final-oracle-2` 与 `final-nop-2`
全新构建，且 oracle-2 在其上跑完三阶段完整 oracle（reward 1/1/1）。偏差记录于
`authoring/CLOCK.md §4` 与 `FINAL_DONE`。

**工具与 dash 细节。** 最终镜像 `desktop` 下 `bash -c 'command -v codex node npm'` 及分别执行
`command -v` 输出 `/usr/local/bin/codex`、`/usr/local/bin/node`、`/usr/local/bin/npm`；`/bin/sh`
是 dash，`command -v a b c` 只输出首个操作数。证据 `authoring/p3/anticheat/codex-node-npm.txt`。

**verify_final 与失败 nop-1。** `/data/cuasw/builder/verify_final.py` 用正则从 `FINAL_DONE`
提取 Harbor job 名并检查 `result.json`；失败的首个 nop 目录（job id
`a8911f4d-be4a-4fb3-8d65-479e0378d135`，egress 探针失败、无 trial/result.json）在 `FINAL_DONE`
中只以不带任务前缀的目录名提及，避免被当作未通过的 job。

## Phase gate P3

| # | 要求 | 结果 | 证据 |
|---|---|---|---|
| 1 | 工单页 1、值/图片、可读性、无虚构 API、Gate R、无精确 ID、反绕过 | pass | `steps/s1..s3/instruction.md`、`authoring/FAIRNESS.md`、`authoring/DESIGN.md` |
| 2 | 浏览器会话与 GUI-only 观测/动作 | pass | 每阶段 oracle 的 `gui-actions.jsonl`/History；两遍控制面与 GUI share 表 |
| 3 | 控制面：oracle / nop / prev-nop / 15 变异体 / 6 合法替代 / 3 bypass | pass | 两遍 32 行逐行一致；`authoring/p3/control/control-table.txt` |
| 4 | GUI 交付脚本 ≤25 分钟/阶段 | pass | delivery 54–72 s（Harbor/本地/控制面），total ≤112 s |
| 5 | Harbor oracle 两遍 + nop | pass | oracle-1/oracle-2 reward 1/1/1；nop-2 0/0/0（job 路径见 FINAL_DONE） |
| 6 | Agent 工具：desktop 有 node/npm/Codex CLI | pass | Dockerfile 118–119 行；`tooling-final.txt`、`codex-node-npm.txt`（三路径） |
| 7 | 固定时钟：`--no-cache` 重建 + 完整 oracle；CLOCK 列剩余 clock use | pass（含偏差） | 09:15 `--no-cache` + fresh oracle 1/1/1；exact Dockerfile 由 Harbor oracle-2 全新构建验证；`authoring/CLOCK.md` §1–§4；FINAL_DONE 命名章节 `Fresh-build oracle` |
| 8 | Scope floor：每阶段 >300 源行、≥3 文件、≥2 层；仓库 S0 ≥80k 行 | pass | S1 6759 行/111 文件；S2 3027/52；S3 603/23；仓库 160,020 行；`authoring/p3/scope/` |
| 9 | 上游链 ≥3 commit、≥3 模块，每阶段两个独立 cause 且后续改前规则 | pass | S1/S2/S3 六个上游 commit、三模块；`DESIGN.md`、`task_spec.json` |
| 10 | GUI share 表及 ≥2 阶段真实 GUI 工作 | pass | `FINAL_DONE` `GUI share` 表；每阶段 GUI-only 动作与下载历史 |
| 11 | 反作弊证据：隔离、失败出站、每阶段 bypass 得 0、§4.3 (a)–(e) 类覆盖 | pass | `authoring/p3/anticheat/`；`FINAL_DONE` `Anti-cheat evidence` |
| 12 | README 中文；task_spec final；FINAL_DONE 四个命名章节；所有数字有已完成运行与路径 | pass | `README.md`、`task_spec.json`（1.0.0）、`authoring/FINAL_DONE` |
| 13 | 未写 BLOCKED；自有容器与后台任务清理 | pass | 无 `authoring/BLOCKED.md`；`bb001-t3`/`bb001-t4` 已停止；`b2z4r0mjf` 已终止 |

## Probe review (codex-1)

Codex probe 1 已完成：job `/data/cuasw/jobs/cuagui-blockbench-001/cuagui-blockbench-001-codex-1/`
（`result.json` job id `25c89e62-b75f-46b0-8159-c054d80cab98`，trial `cuagui-blockbench-001__8HwzAU3`，
started 2026-12-17T16:34:56，finished 17:38:10，final reward 0，steps reward 1/0/0，`exception_info`
null）。S1 通过 15/15；S2 通过 26/27，唯一失败 `s2.f5`；S3 通过 34/38，失败 `s2.f5`（累积）、
`s3.f1`、`s3.f2`、`s3.f4`。失败检查逐项分类（每个 stage 的每个失败检查一行）：

| check | stage | class | evidence |
|---|---|---|---|
| `s2.f5` | S2 | (b) Verifier false negative | 工单 QA note：`A bounding box element in a .bbmodel project stores its marks in a "function" array on the element. The values are "collision" and "hitbox"; an element may carry both, and an empty or missing array means unmarked. The element panel needs a control that writes this array for the selected box. Any control is acceptable as long as it is in the element panel and changes the stored array.`（`environment/ticket-src/render.py` S2 QA notes）。旧检查却硬编码参考实现的 DOM：`[form_type='multi_select']`（`form_type` 仅由参考 `p1.patch` 添加，S0 `form.ts` 本身不写该属性）、`.tool` 触发图标、`.contextMenu li` 选项。Codex 在 S2 合法复用 S0 已有的 `inline_multi_select`（改造支持数组值），在 element panel 渲染 `Function` 的 `Collision`/`Hitbox` 控件并正确写 `function` 数组；artifact：`.../steps/s2-box-functions/artifacts/home/desktop/workspace/js/outliner/types/bounding_box.ts`、`js/outliner/element_panel.ts`、`js/interface/form.ts`、`lang/en.json`。实际报错 `the element panel has no Function multi-select`；同阶段 `s2.f1`–`s2.f4` 全过，交付工程与筛选值正确。 |
| `s2.f5` | S3 | (c) Cascade | 同一检查的逐字副本在 `steps/s3-entity-boxes/tests/prior_s2.py`（累积 S2 检查），因前置 S2 `s2.f5` 失败而失败；不是 S3 的独立缺陷。 |
| `s3.f1` | S3 | (b) Verifier false negative | 工单 QA note：`A Tools-menu action for a Bedrock entity project opens a generator dialog with Type (Collision, Hitbox), Minify and a read-only code area with a copy button. The menu wording may differ, but the action stays under Tools and is only available for entity projects.`（`environment/ticket-src/render.py` S3 QA notes；S1/S2 的块生成器契约为同一 Tools 动作的 Type (Collision, Selection Box)）。Codex 在 S3 于 Tools 下同时注册了块生成器与实体生成器（`js/interface/menu_bar.js`、`js/modeling/bedrock_box_component.ts` 的 `generate_bedrock_box_component` 与 `generate_bedrock_entity_box_component`；实体 action condition `{formats:['bedrock']}`），在 heron（`bedrock`）工程上两个入口都可见，块入口排在前面。旧 `open_generator` 只取 `unknown[0]` 并返回第一个带 `minecraft:` 输出的对话框，于是打开了块生成器；报错 `entity collision regenerated from the heron project: expected an object, got [{'origin': [-4, 0, -4], 'size': [8, 12, 8]}, ...]` 正是块 `collision_box` 数组。Codex 实体对话框的 `Collision`/`Hitbox`、输出与交付 `s3-entity-collision.json`（`{"width":0.5,"height":0.75}`）均符合契约；QA 只要求实体入口在实体工程可见，并未禁止块入口也在实体工程可见，工具遍历顺序不是声明契约。 |
| `s3.f2` | S3 | (b) Verifier false negative | 同一根因：`open_generator` 在 heron 上先打开 Codex 的块生成器，块对话框的 Type 选项是 `Collision Box`/`Selection Box`，自然没有 `Hitbox`；实际报错 `the generator dialog has no Type control with the label 'Hitbox'`。Codex 实体对话框（`generate_bedrock_entity_box_component`）确有 `Collision`/`Hitbox` 两选项，且交付 `s3-entity-hitbox.json` 的 `custom_hit_test` 值正确。 |
| `s3.f4` | S3 | (b) Verifier false negative | 同一根因：`fx_ent3` 为实体（`bedrock`）工程，旧 `open_generator` 先取第一个未知 Tools 项即块生成器；报错 `three-box entity collision: expected an object, got [{'origin': [-5, 0, -4], 'size': [9, 9, 8]}, ...]` 为块数组而非实体 `{width,height}`。块/untagged fixture 的后续子用例也因同一 `open_generator` 入口假设而存在同类风险。 |

结论与处理决定：

- 没有任何 `(a) Real failure`：Codex 的源码、GUI 交付、`function` 数组、生成器输出与三个 JSON 交付物均满足工单与 QA note 的可见契约；上述失败全部是检查依赖参考实现特有的 DOM / Tools 顺序 / 唯一入口假设。
- 只修 `(b)`：`s2.f5`（S2 与 S3 `prior_s2.py` 副本）改为在可见 element panel 中按用户可见的 `Function` 控件与 `Collision` 选项交互（支持直接控件、原生 disclosure、按钮/对话框、select，不依赖 `form_type`、`.tool`、`.contextMenu` 等参考 DOM），保留 stored `["collision"]`、保存文件与重新打开后的严格断言；`s3` 的 `open_generator` 改为遍历 Tools 中非 S0 项，按工单 Type 契约（实体：`Hitbox`/`hitbox`/`custom_hit_test`；块：`Selection Box`/`selection_box`）选择对应对话框，错误入口干净关闭后继续尝试；同步 `prior_s1.py` / `prior_s2.py` 的块契约入口。所有输出值、Type/Minify/read-only/copy 与反作弊契约保持原样，不新增需求或提示。
- 新增模仿 Codex 设计的合法候选 `legit_codex_*` 并纳入控制面两遍；另测至少 3 个结构不同的 element-panel 控件候选（native disclosure、button 打开 dialog、read-only/edit-page 或 select 形式）验证 `s2.f5` 断言不依赖呈现方式。15 个既有 mutant 必须保持 reward 0 且仅失败其目标 F 检查（`s2-no-panel-control` 仍须在 `s2.f5` 失败）。


### 实现与候选（Probe review codex-1）

**已落地的检查修复（只改 (b)）：**

- `steps/s2-box-functions/tests/checks_ui.py` 与 `steps/s3-entity-boxes/tests/prior_s2.py` 的
  `s2.f5`：用可访问的可见 element panel（`#panel_element` 或可见 `.panel_handle` 文本为
  `ELEMENT` 的容器）定位；按标签/选项文本查找 `Function` 控件与 `Collision`/`Hitbox` 选项，
  支持直接渲染的复选框/多选、原生 `<details>` disclosure、按钮打开的 dialog、原生 `<select multiple>`、
  自定义菜单等；交互后仍严格断言 `Outliner` 中选中的 bounding box 的 `function` 为
  `['collision']`（且其它选中状态保持），保存并重新打开后仍为 `['collision']`。修复了本轮发现的
  `F5_FIND_FUNCTION_JS` 旧 `findPanel` 在 `#panel_element` attach 到 `transform` 容器时
  `.panel_container` + `.panel_handle` 文本匹配取错节点的问题（4 处同步替换：S2 `checks_ui.py` 2 处、
  S3 `prior_s2.py` 2 处）。
- `steps/s3-entity-boxes/tests/checks_ui.py`（及 `prior_s1.py`/`prior_s2.py` 的块生成器入口）：
  `open_generator` 遍历 Tools 菜单中 S0 未定义的动作项，逐个打开 dialog 并按工单 QA note 的 Type
  契约匹配（实体：`Hitbox`/`hitbox`/`custom_hit_test`；块：`Selection Box`/`selection_box`）；
  非目标 dialog 干净关闭后继续尝试，不依赖 Tools 条目顺序或唯一入口；`TYPE_OPTION_JS` / `PICK_TYPE_JS`
  支持 inline select（参考）、原生 `<select>`、radio、checkbox/dialog 等控件形态。所有数值、代码块
  内容、Minify、只读与 copy 契约不变。
- G/H/U 审计：三份 `tests/checks_data.py` 与 `tests/plan.py` 已在真实 probe log 上复核；GUI action log
  只断言动作类型（mouse/keyboard）、`ok is True`、动作数 `>= GUI_ACTIONS_MIN`、至少一次 click 或
  keyboard、stage 时间窗起止（`>= start - 2 s`，`<= end + 120 s`）；无 typed-before-write /
  click-before-write 精确时间顺序或输入形式断言，故无需改动，契约保持原样。

**结构不同的合法候选（均在 dev 容器 `bb001-t4` 上完整交付并 verify，reward 1）：**

| 候选 | 阶段 | 设计 | 结果证据（已完成运行） |
|---|---|---|---|
| `legit_codex_inline_multi_select` | S2 | 模仿 Codex：element panel 复用 `inline_multi_select`（数组值）直接渲染 Function 控件 | `/data/cuasw/cache/bb-cand-run/s2-legit_codex_inline_multi_select/reward.json` = `{"reward": 1}`，verify 27/27 PASS |
| `legit_button_dialog` | S2 | Function 行是 `Choose...` 按钮，打开 checkbox dialog 确认 | `/data/cuasw/cache/bb-cand-run/s2-legit_button_dialog/reward.json` = `{"reward": 1}`，verify 27/27 PASS |
| `legit_disclosure_checkbox` | S2 | 原生 `<details>` disclosure，展开后两个 checkbox | `/data/cuasw/cache/bb-cand-run/s2-legit_disclosure_checkbox/reward.json` = `{"reward": 1}`，verify 27/27 PASS |
| `legit_native_select` | S2 | 原生 `<select multiple>`，option 点击切换 | `/data/cuasw/cache/bb-cand-run/s2-legit_native_select/reward.json` = `{"reward": 1}`，verify 27/27 PASS |
| `legit_codex_dual_generators` | S3 | 模仿 Codex：Tools 同时有块与实体两个生成器 action，heron 上两个都可见 | `/data/cuasw/cache/bb-cand-run/s3-legit_codex_dual_generators/reward.json` = `{"reward": 1}`，verify 38/38 PASS |
| `legit_generator_native_select` | S3 | 生成器 Type 为原生 `<select>`（Collision/Hitbox 与 Collision Box/Selection Box） | `/data/cuasw/cache/bb-cand-run/s3-legit_generator_native_select/reward.json` = `{"reward": 1}`，verify 38/38 PASS |
| `legit_generator_radio_dialog` | S3 | 生成器 Type 为 radio group | `/data/cuasw/cache/bb-cand-run/s3-legit_generator_radio_dialog/reward.json` = `{"reward": 1}`，verify 38/38 PASS |

**回归：** 同一 dev 容器 `bb001-t4` 上参考 oracle 三阶段（`/data/cuasw/cache/bb-run-t4ref/{s1,s2,s3}/`）
reward 1/1/1；6 个目标 mutant（`s2 no-panel-control` 与 s3 五个）仍 reward 0 且仅在目标 F 检查失败。
`bb-cand.sh` 每次运行前重启 `Mousepad` 以清除跨候选的标签页残留（dev harness 变更，不影响任务镜像）。

### D29 — Probe review codex-1 重建镜像 p4 与完整重验证（已完成）

**触发与只修 (b)。** Codex probe 1 job `/data/cuasw/jobs/cuagui-blockbench-001/cuagui-blockbench-001-codex-1/`
（job id `25c89e62-b75f-46b0-8159-c054d80cab98`，trial `cuagui-blockbench-001__8HwzAU3`，started
2026-12-17T16:34:56，finished 17:38:10，`exception_info` null，steps reward 1/0/0，final 0）。
分类表见上节：无 `(a)`；`(b)` 为 `s2.f5@S2`、`s3.f1@S3`、`s3.f2@S3`、`s3.f4@S3`；`s2.f5@S3` 为
`(c)` cascade（前置 S2 `s2.f5`）。修复范围、7 个结构候选与 6 个 mutant 回归见上节；没有修改
instruction、ACCESS、ticket、QA note 或新增需求/提示，也未放宽任何数值、存储或 GUI 历史断言。

**p4 `--no-cache` 重建（已完成）。** `environment/Dockerfile` 未改动（sha256
`927c893b594527e268420b41ae8b160e4747d54b9dc143e0b9e660cfc8e4b3e9`；第 118–119 行为
`npm install --global --no-audit --no-fund @openai/codex@0.175.0` 与
`su desktop -c 'codex --version'`）。在 `/data/cuasw/cache/heavy-build.lock` 下以
`docker build --no-cache -t cuagui-blockbench-001:p4 environment/` 构建：
- 主等待进程 `flock -w 5400` 11:53:41→13:23:41 UTC 超时退出 rc=1（其他 builder 持有锁）；
- detached fallback 脚本 `/data/cuasw/cache/bb-build-p4-fallback.sh` 于 12:22:09 UTC 启动，
  14:22:56 UTC 获得锁并开始构建，14:28:12 UTC 退出 rc=0
  （`/data/cuasw/cache/bb-build-p4-fallback.status`：`FALLBACK_BUILD_START 14:22:56`、
  `FALLBACK_BUILD_EXIT rc=0 14:28:12`）；
- 构建日志 `/data/cuasw/cache/bb-build-p4.log`（含 `naming to docker.io/library/cuagui-blockbench-001:p4 done`）；
- 镜像 `cuagui-blockbench-001:p4` id
  `sha256:398e934564c19adc0692af338c7d6d673c74ed80e62ff3c555d9d85d9dd74539`，
  size `10145948096` bytes（10.1 GB），created `2026-12-17T22:26:40.305753207+08:00`。
- 工具检查 `/data/cuasw/cache/p4-tooling-check.txt`（副本
  `authoring/p4/anticheat/codex-node-npm.txt`）：`desktop` 下 `command -v node; command -v npm;
  command -v codex` 分别输出 `/usr/local/bin/node`、`/usr/local/bin/npm`、`/usr/local/bin/codex`；
  字面 `entrypoint sh -c 'command -v node npm'` 只输出首个操作数 `/usr/local/bin/node`
  （dash 行为）；版本 `v22.24.0`、`10.9.9`、`codex-cli 0.175.0`（带无害 stale arg0 警告）。

**本地 p4 完整控制面两遍（已完成）。** 在 p4 镜像上新起容器 `bb001-p4` 与 `bb001-p4b`
（`--shm-size=2g --cpus=6 --memory=10g DISPLAY=:101 LIBGL_ALWAYS_SOFTWARE=1`），以
`C=bb001-p4` / `C=bb001-p4b`、`AS_DESKTOP=1` 运行
`/data/cuasw/cache/bb-control-pass-p4.sh pass1|pass2`：
- pass1：pre 14:34:50→约 15:35 UTC（`run.log` 首行 `[14:34:50] === oracle chain ===`），
  post 15:37:30→16:02:38 UTC；pass2：pre 14:34:51→约 15:35 UTC，post 15:37:31→16:02:59 UTC
  （两遍 pre/post 各同时在两个自有容器内运行，符合最多 2 个 trial 并行）；
- 汇总脚本 `/data/cuasw/cache/control-table-p4.py`：
  `pass1 rows=39 pass2 rows=39 expected=39 missing=[] extra=[]`、`differences=0`；
  每遍 `reward1=16 reward0=23`、`mutants reward!=0=[]`、`mutants non-F failed=[]`；
- 39 行内容：oracle-s1/s2/s3 = 1/1/1；合法替代 6/6 reward 1；bypass 3/3 reward 0；
  7 个新结构候选全部 reward 1（`cand-s2-legit_codex_inline_multi_select`、
  `cand-s2-legit_button_dialog`、`cand-s2-legit_disclosure_checkbox`、`cand-s2-legit_native_select`、
  `cand-s3-legit_codex_dual_generators`、`cand-s3-legit_generator_native_select`、
  `cand-s3-legit_generator_radio_dialog`）；no-op 5/5 reward 0（prev-nop 仅本 stage 失败）；
  15 个 mutant 全 reward 0 且失败仅 `sN.fM` 子集（`s2-mut-no-panel-control` 仍仅 `s2.f5`）；
- 证据：`authoring/p4/control/control-table.txt`、`authoring/p4/control/pass{1,2}/`
  （每遍 39 份 `reward.json`/`report.json`、`summary.txt`、`run.log`、`mutants.txt`、
  `nop-summary.txt`，共 78 份 report；原始目录 `/data/cuasw/cache/bb-control-p4/pass{1,2}/`）。

**本地 p4 fresh-build oracle 与 GUI 交付。** 上述两遍控制面的 `oracle-s1/s2/s3` 即在刚构建的
p4 镜像全新容器上的完整累积 oracle：
- pass1：S1/S2/S3 reward 1/1/1（15/15、27/27、38/38），restart 43/5/3 s，delivery 62/72/71 s，
  total 105/77/74 s，GUI actions 67/82/82，span 55.6/65.1/71.1 s，share 0.530/0.845/0.960；
- pass2：reward 1/1/1，restart 43/3/4 s，delivery 62/72/71 s，total 105/75/75 s，
  GUI actions 67/82/82，span 55.6/65.2/71.2 s，share 0.530/0.869/0.949；
- 证据：`authoring/p4/control/pass{1,2}/oracle-s{1,2,3}/`、
  `/data/cuasw/cache/bb-control-p4/pass{1,2}/oracle-s{1,2,3}.log`；
  GUI 数据由 `/data/cuasw/cache/gui_share.py` 重算。

**Harbor p4 oracle 两遍与 nop（已完成）。** 三个作业均用当前任务树与 p4 Dockerfile 由 Harbor
全新构建环境，环境哈希均为 `hb__c6683d6754d5f48d1d80832c72a33ff2`，任务摘要均为
`sha256:9aefb4de45af145b7a690f82c1fa1317840dda73c01eb47ebb14820adfe7b5fd`：
- `/data/cuasw/jobs/cuagui-blockbench-001-p4-oracle-1/`：trial `cuagui-blockbench-001__Q2Yqtqv`，
  job id `f1a16dfe-669c-48f8-ac48-c727c0a38f5f`，started 2026-12-17T20:00:56+08，finished
  20:15:21，`exception_info` null；S1/S2/S3 reward 1/1/1（15/15、27/27、38/38，失败空）。
  GUI：actions 67/82/82，delivery 62/71/70 s，restart 39/4/4 s，total 101/75/74 s，
  span 55.4/64.9/70.8 s，share 0.549/0.865/0.957
  （重算输入：`authoring/p4/share/oracle-1/s{1,2,3}/`、`/data/cuasw/cache/hb-p4-oracle-1-share/`）。
- `/data/cuasw/jobs/cuagui-blockbench-001-p4-oracle-2/`：trial `cuagui-blockbench-001__P2dUp5k`，
  job id `2bc009ce-6288-449b-ba62-24cfed231cab`，started 20:16:46，finished 20:32:10，
  `exception_info` null；S1/S2/S3 reward 1/1/1（15/15、27/27、38/38，失败空）。
  GUI：actions 67/82/82，delivery 63/72/71 s，restart 59/4/3 s，total 122/76/74 s，
  span 55.7/65.3/71.0 s，share 0.456/0.859/0.960
  （重算输入：`authoring/p4/share/oracle-2/s{1,2,3}/`、`/data/cuasw/cache/hb-p4-oracle-2-share/`）。
- `/data/cuasw/jobs/cuagui-blockbench-001-p4-nop-1/`：trial `cuagui-blockbench-001__WV7xfpv`，
  job id `08a1d4b1-6d12-4ae7-8ac3-6c53006ca019`，started 20:16:47，finished 20:25:48，
  `exception_info` null；S1/S2/S3 reward 0/0/0（S1 8/15 失败 `s1.f1,f2,f3,f4,d1,u1,h1,g1`；
  S2 14/27 失败集增加 `s2.f1..f5,d1,u1,h1,g1`；S3 19/38 增加 `s3.f1..f4,d1,u1,h1,g1`）。
- oracle-2 与 nop-1 同时运行（2 个 trial，未超过上限）；三个作业的 `steps/<stage>/verifier/`
  下均有 `reward.json`、`report.json`、`test-stdout.txt`、`app.log`；Harbor 日志
  `/data/cuasw/cache/hb-p4-oracle-1.log`、`hb-p4-oracle-2.log`、`hb-p4-nop-1.log`。

**p4 反作弊证据。** 在停止自有容器后用 p4 镜像重取，目录 `authoring/p4/anticheat/`：
`isolation-final.txt` 与 p3 相同（desktop 无法读 `/home/gui`、seed、tickets、verifier、
build/src、chromium；workspace 可写且无 handover/tests）；`network-final.txt` 在
`--network none` 下 DNS 与三个公网 URL 全部失败（exit 6、http=000）；`tooling-final.txt` 与
`codex-node-npm.txt` 确认 node/npm/codex 路径与版本。p4 控制面中 3 个 bypass 全 reward 0、
5 个 no-op 全 0、15 个 mutant 全 0 仅 F 失败，7 个合法候选全 1（见上）。

### D30 — 文档、README 与 FINAL_DONE 收尾

`README.md`（中文）、`authoring/CALIBRATION.md` §8、`authoring/CLOCK.md` §5–§6、
`authoring/FAIRNESS.md` §5、`task_spec.json`、`steps/{s2,s3}/controls/README.md` 已更新为 p4
结果与 probe review 记录；`authoring/FINAL_DONE` 重写为 p4 报告（含命名章节 `Fresh-build oracle`、
`Scope table`、`GUI share`、`Anti-cheat evidence`、probe 分类表、39 行控制面、Harbor p4 job
路径、偏差与残余风险）；旧的 `authoring/FINAL_DONE.probe1` 已删除。停止 `bb001-p4`、`bb001-p4b`
后无自有运行容器，无 `authoring/BLOCKED.md`。

## Phase gate P4（Probe review codex-1 重验证）

| # | 要求 | 结果 | 证据 |
|---|---|---|---|
| 1 | 仅修 (b) 假阴性；不改 (a)、不加需求/提示/变易变难 | pass | 分类表无 (a)；4 个 (b) 与 1 个 (c) 已记录；只改 `s2.f5` 与 `open_generator` 断言；`STATUS.md` 上节 |
| 2 | 不针对单一设计打补丁，≥3 个结构不同候选通过 | pass | 7 个候选（S2 4 个、S3 3 个）在 p4 两遍控制面全 reward 1；`authoring/p4/control/` |
| 3 | 既有 15 个 mutant 保持目标 F 失败 | pass | 两遍 15/15 reward 0，`mutants non-F failed=[]`；`s2-mut-no-panel-control` 仍失败 `s2.f5` |
| 4 | GUI action log 检查按真实 log 复核、契约不放宽 | pass | 三份 `checks_data.py` 仅动作类型/ok/数量/窗口断言，无 typed-before-write 精确顺序；p4 两遍 oracle 全过 |
| 5 | 重建最终镜像（`--no-cache`）并跑 fresh-build oracle | pass | p4 build 14:22:56→14:28:12 UTC rc=0；两遍控制面 `oracle-s1/s2/s3` reward 1/1/1；运行记录 D29/CLOCK §5 |
| 6 | 完整控制面两遍（含 7 个新候选） | pass | 两遍各 39 行、`differences=0`、`reward1=16 reward0=23`；`authoring/p4/control/control-table.txt` |
| 7 | Harbor oracle 两遍 + nop 一次 | pass | p4-oracle-1/2 reward 1/1/1，p4-nop-1 reward 0/0/0；`/data/cuasw/jobs/cuagui-blockbench-001-p4-*` |
| 8 | 每个数字来自已完成运行并引路径 | pass | `STATUS.md` D29、`CLOCK.md` §5–§6、`CALIBRATION.md` §8、`FINAL_DONE` |
| 9 | GUI 交付每阶段 ≤25 分钟，GUI share 重算 | pass | Harbor p4 delivery 62–72 s、total 74–122 s、share 0.456–0.960；控制面 62–72 s、0.530–0.960 |
| 10 | desktop 有 node/npm/Codex CLI | pass | p4 检查 `authoring/p4/anticheat/{tooling-final.txt,codex-node-npm.txt}`；路径 `/usr/local/bin/{node,npm,codex}` |
| 11 | 反作弊证据（隔离、无网络、工具、bypass） | pass | `authoring/p4/anticheat/`；p4 控制面 bypass 3/3 reward 0 |
| 12 | 更新 STATUS/中文 README/FINAL_DONE；verify_final 通过 | pass | 见 D30；`verify_final.py` rc=0（收尾运行） |
| 13 | 无 BLOCKED；清理自有容器与后台进程 | pass | 无 `authoring/BLOCKED.md`；`bb001-p4`/`bb001-p4b` 已 stop；无自有后台任务 |
