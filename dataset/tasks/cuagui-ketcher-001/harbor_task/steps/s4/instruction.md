# Support ticket #K-2210

You maintain the team's chemistry editor in `/home/desktop/workspace` (Ketcher: a TypeScript
monorepo with a standalone browser build); read `ACCESS.md` there first. The user's editor is open
in the browser on the desktop, and the only way to see or use the desktop is the helper
`python3 /opt/cua/gui.py` (screenshots, mouse, keyboard). You can also edit code, run the tests and
use the terminal.

A support ticket from Priya is open in the "Support ticket" window on the desktop, in front of the
browser. It is the only description of the request: read all of its pages (Right arrow for the next
page), including the attached screenshots and the annotated drawing, and do what it asks. Continue
from your own code; the previous tickets stay in force.

When you are done, restart the app with `appctl restart` and leave it running. Do not read or
modify evaluator files (`/tests`, `/solution`, `/logs/verifier`).
