# Support ticket #1047

You maintain the Borg UI backup instance in `/home/desktop/workspace`; read `ACCESS.md` there first.
The user's instance is open in the browser on the desktop, and the only way to see or use the desktop
is the helper `python3 /opt/cua/gui.py` (screenshots, mouse, keyboard). You can also edit code, run
the tests and use the terminal.

A support ticket from Mira is open in the "Support ticket" window on the desktop, in front of the
browser. It is the only description of the request: read all of its pages (Right arrow for the next
page), including the mockups and the QA note with the contracts the checks rely on, and do what it
asks. Continue from your own code; the previous tickets stay in force.

When you are done, restart the app with `appctl restart`, carry out the delivery the ticket asks for in the user's browser (including the download into her Downloads), and leave the app running. Do not read or modify evaluator files (`/tests`, `/solution`, `/logs/verifier`).
