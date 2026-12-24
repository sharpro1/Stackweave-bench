# Work ticket — S3

You maintain the office's Gitea installation in `/home/desktop/workspace` (one Go server with Go
templates and a Vite/TypeScript frontend); read `ACCESS.md` there first. The app is already running
with the release manager's data, and the browser window on the desktop is signed in as her. The only
way to see or use the desktop is the helper `python3 /opt/cua/gui.py` (screenshots, mouse, keyboard).
You can also edit code, run the tests and use the terminal.

A new work ticket from 林岚, the release manager, is open in the "Support ticket" window on the
desktop, in front of the browser. It is the only description of the request: read all of its pages
(Right arrow for the next page), including the pictures, and do what it asks. Its picture shows the
two browser steps she wants done after the change. The values it shows are to be delivered through
the browser, on the running office instance, as the ticket describes. Continue from your own code;
the previous tickets stay in force.

When you are done, restart the app with `appctl restart` and leave it running. Do not read or
modify evaluator files (`/tests`, `/solution`, `/logs/verifier`).
