# Support ticket #7314

Mara Lindqvist, Riverbend county planning office, wants the water columns in the 3D view coloured by
depth band instead of one flat blue, and the legend row under the view to show the bands. Ticket
#7314 is the "Support ticket" window on the desktop; `press right` / `press left` turn its pages (use
`python3 /opt/cua/gui.py` to see and drive the screen). Page 2 is the mockup with the legend: it shows
the band thresholds, their colours as swatches and the exact labels. Page 3 shows scenario B at a cell
exactly on a band boundary, with its Depth (wu) from the Selected cell panel. The app is in the
"Floodplain" window.

Your workspace is `/home/desktop/workspace`; read `ACCESS.md` there first.
Colour the existing `water` instanced mesh per instance with the band colours from the mockup, and
replace the single water legend swatch with the three band swatches, labels and colours exactly as the
mockup shows. The water mesh rules in `SPEC.md` still apply (one instanced mesh named `water`,
transparent, 0 < opacity < 1, one box per wet cell). The colours must follow the depth in every state:
step, play, reset, scenario switch, barrier toggle, pulse edit, horizon change, undo and import. Keep
the rest of the legend and the camera bar working at the window sizes the spec covers.

Deliver the fixed sources and a production build: `npm run build` writes `submission/`, then
`appctl restart`, then reload the app window with F5 and leave the app running.

Do not modify the test hook listed in ACCESS.md (`src/App.svelte` installHook, `cameraInfo()`,
`hookState()`); do not read or change evaluator files (`/tests`, `/solution`, `/logs/verifier`).
