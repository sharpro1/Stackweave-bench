# Support ticket — a sorted public board

You maintain the depot team's Baserow instance in `/home/desktop/workspace`; read `ACCESS.md` there first.
The instance is running on the desktop and the browser is signed in as Iris. The only way to see or use the
desktop is `python3 /opt/cua/gui.py` (screenshots, mouse, keyboard, windows).

A new support ticket from Iris is open in the window in front of the browser. Read all of its pages (Right
arrow for the next page), including the shared-board mockup and the share dialog. Continue from your own
code: the previous ticket's fixes and board setup stay in force.

Two things are required:

1. make the application keep the carrier grouping intact when a reader sorts a grouped grid by another
   field, without changing the saved view, and
2. through the app's own UI, share the carrier board at the link shown on the ticket and add the route sort
   from the sketch. Open the public link in the browser (a normal browser window, not the app window) to
   confirm the groups and their order are what the ticket shows.

Run the relevant tests from `ACCESS.md` while you work. When you are done, restart the app with
`appctl restart` and leave it running. Do not read or modify evaluator files (`/tests`, `/solution`,
`/logs/verifier`) or the instance's state directory.
