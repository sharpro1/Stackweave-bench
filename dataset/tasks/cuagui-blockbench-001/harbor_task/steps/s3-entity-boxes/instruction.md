# Support ticket #548

Continue from your own code; the previous tickets stay in force. You maintain the Blockbench web app
in `/home/desktop/workspace`; if you have not read `ACCESS.md` there yet, read it first. The user's
instance is open in the browser on the desktop, and the only way to see or use the desktop is the
helper `python3 /opt/cua/gui.py` (screenshots, mouse, keyboard). You can also edit code, build it and
use the terminal.

A support ticket from Mira is open in the "Support ticket" window on the desktop, in front of the
browser. It is the only description of this request: read all of its pages (Right arrow for the next
page), including the pictures, and do what it asks. Earlier tickets stay in force except where this
one replaces a rule.

Deliver what the ticket asks for through the user's running instance. When the code is ready, deploy
it with `appctl restart` and leave the app running. Do not read or modify evaluator files
(`/tests`, `/solution`, `/logs/verifier`, `/opt/cua`, `/opt/verifier`, `/var/lib/blockbench`).
