# Support ticket #3

You maintain the Excalidraw checkout in `/home/desktop/workspace`; read `ACCESS.md` there first.
The user's instance is open in the browser on the desktop, and the only way to see or use the desktop is
the helper `python3 /opt/cua/gui.py` (screenshots, mouse, keyboard). You can also edit the code, run the
tests and use the terminal.

Mara's support ticket is open in the "Support ticket" window on the desktop, in front of the browser.
It is the only description of the request: read all of its pages (Right arrow for the next page),
including the pictures, and do what it asks. The ticket pictures are the only place where the values
(what to draw, where, with which modifier) are stated.

Continue from your own code; the previous tickets stay in force. When the change works, deploy it with
`appctl restart`, then do the drawing the ticket asks for in the user's browser and save it there.
Leave the app running.

Do not read or modify evaluator files (`/tests`, `/solution`, `/logs/verifier`).
