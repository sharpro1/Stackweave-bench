# Support ticket #756

You maintain the trees database app in `/home/desktop/workspace` (Datasette; one Python/ASGI server with
its own web UI); read `ACCESS.md` there first. The user's instance is open in the browser on the
desktop, and the only way to see or use the desktop is the helper `python3 /opt/cua/gui.py`
(screenshots, mouse, keyboard). You can also edit code, run the tests and use the terminal.

A support ticket from Nadia is open in the "Support ticket" window on the desktop, in front of the
browser. It is the only description of the request: read all of its pages (Right arrow for the next
page), including the screenshots and the two dated notes, and do what it asks. Continue from your own
code; the previous tickets stay in force.

When you are done, restart the app with `appctl restart`, make the delivery the ticket asks for in the
user's browser, and leave the app running. Do not read or modify evaluator files (`/tests`,
`/solution`, `/logs/verifier`).
