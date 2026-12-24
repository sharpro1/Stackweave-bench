# Support ticket — grouped run boards

You maintain the depot team's Baserow instance in `/home/desktop/workspace` (a Django + Nuxt monorepo);
read `ACCESS.md` there first. The instance is running on the desktop and the browser is signed in as Iris,
the user. The only way to see or use the desktop is the helper `python3 /opt/cua/gui.py` (screenshots,
mouse, keyboard, windows). You can also edit the code, run the offline tests and use the terminal.

A support ticket from Iris is open in the window in front of the browser. It is the only description of the
request: read all of its pages (Right arrow for the next page), including the two board sketches, the photo
of the broken board, the run list in Downloads and the page about moving runs between headings, and do what
it asks.

The request has two parts, both required:

1. fix the application so grouping by a multiple-select or collaborator field gives each distinct combination
   of values exactly one heading (showing all of that combination's values), puts every run only under its own
   combination, reserves the blank heading for runs with no value, keeps the heading order stable, and lets
   runs be dragged to reorder inside a heading or, by changing their grouped values, move to another heading
   (including clearing them on the empty heading) with a single undo reverting the whole move; this needs
   the shipable code in the workspace, and
2. use the running app's own UI to arrange the two boards as sketched and to import the extra runs from the
   file the ticket points at (the app's file picker opens in the user's Downloads).

Run the relevant tests from `ACCESS.md` while you work. When you are done, restart the app with
`appctl restart`, leave it running, and make sure the boards in the UI show the result. Do not read or modify
evaluator files (`/tests`, `/solution`, `/logs/verifier`) or the instance's state directory.
