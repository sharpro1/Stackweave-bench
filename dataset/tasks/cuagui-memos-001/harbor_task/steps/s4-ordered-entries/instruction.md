# Support ticket MS-4414

You maintain the lab's Memos instance in `/home/desktop/workspace`; read `ACCESS.md` there first. The
user's instance is open in the browser on the desktop, and the only way to see or use the desktop is the
helper `python3 /opt/cua/gui.py` (screenshots, mouse, keyboard). You can edit code and run builds and
tests. There is no network.

A support ticket from Maya is open in the "Support ticket" window on the desktop, in front of the
browser. It is the only description of the request: read all of its pages (Right arrow for the next
page), including the screenshots, and do what it asks. Do not edit `handover/`.

Work on the real instance, which keeps its data in `/var/lib/memos`; it is not readable from your
account and must not be copied. You change code in the workspace, then `appctl restart` builds and runs
it. Leave the app running at the end.
Do not read or modify evaluator files (`/tests`, `/solution`, `/logs/verifier`).
