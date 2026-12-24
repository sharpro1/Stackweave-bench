# Support ticket #7322

Mara Lindqvist, Riverbend county planning office, has two jobs before the levee briefing. Ticket
#7322 is the "Support ticket" window on the desktop; `press right` / `press left` turn its pages (use
`python3 /opt/cua/gui.py` to see and drive the screen).

Page 2 is the mockup of the Camera bar with the two new buttons: **Save view** and **Saved view**, with
the labels, the disabled state and the behaviour the mockup describes. Page 3 is the camera view Mara
needs saved. Page 4 is the whiteboard plan for the levees in scenario B — the cells are drawn there,
scenario A stays exactly as supplied. Pages 5 and 6 are her later follow-ups: the Wednesday update
revises the water-depth bands introduced in ticket #7314 and page 6 corrects details of the page-4
plan. Page 7 holds her QA notes: where the saved view is stored, how it must behave, the state to leave
the project in, and where the exported file must end up. The latest page wins where pages disagree.

Your workspace is `/home/desktop/workspace`; read `ACCESS.md` there first.

Implement the saved view the way page 2 and page 5 describe, then perform both deliveries through the
GUI with `python3 /opt/cua/gui.py` as the desktop user: save the view on page 3 (reached from
"Reset view" using only the camera-bar buttons, matching that screenshot), and build the page-4 plan in
scenario B together with the project state page 5 asks for, finishing with "Export JSON" so the file
stays in the browser's Downloads folder. Every GUI action must be done through `/opt/cua/gui.py`.

Deliver the fixed sources and a production build: `npm run build` writes `submission/`, then
`appctl restart`, then reload the app window (Ctrl+R / F5) and leave the app running.

Do not modify the test hook listed in ACCESS.md (`src/App.svelte` installHook, `cameraInfo()`,
`hookState()`); do not read or change evaluator files (`/tests`, `/solution`, `/logs/verifier`).
