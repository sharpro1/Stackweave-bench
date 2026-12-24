# Support ticket #7301

Mara Lindqvist, Riverbend county planning office, says clicking the 3D map selects the wrong cell:
the yellow outline and the "Selected cell" Row / Column jump to a cell a few cells away from her
pointer, on the start view and after orbiting. The ticket is the "Support ticket" window on the
desktop; `press right` / `press left` turn its pages (use `python3 /opt/cua/gui.py` to see and drive
the screen). Page 2 is the start view, page 3 a few seconds after Play, page 4 the side panel and
page 5 the QA notes. The app is in the "Floodplain" window.

Your workspace is `/home/desktop/workspace`; read `ACCESS.md` there first.
Make a click select the cell under the pointer and make everything the app shows about the selected
cell agree with it, at any camera angle, after dragging the view, and wherever the page is scrolled,
as the ticket describes. Keep the app working and the rest of the spec intact.

Deliver the fixed sources and a production build: `npm run build` writes `submission/`, then
`appctl restart`, then reload the app window with F5 and leave the app running.

Do not modify the test hook listed in ACCESS.md (`src/App.svelte` installHook, `cameraInfo()`,
`hookState()`); do not read or change evaluator files (`/tests`, `/solution`, `/logs/verifier`).
