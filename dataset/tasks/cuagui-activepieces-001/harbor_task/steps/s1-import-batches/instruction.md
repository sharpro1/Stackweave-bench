# Support ticket #AP-1841

You maintain the Activepieces instance in `/home/desktop/workspace`; read `ACCESS.md` there first.
The instance is open in the browser on the desktop; the only way to see or use the desktop is
`python3 /opt/cua/gui.py` (screenshot, click, type, keys). You can also edit code and run its tests.

A support ticket from Dana is open in the "Support ticket" window on the desktop, in front of the browser.
It is the only description of the request: read all its pages (Right arrow for the next), including the photos.

Technical facts your work is checked against (they do not replace the ticket):
- The step is stored as action type `PROCESS_IN_BATCHES`; its settings are `items` and `batchSize`
  (a whole number ≥ 1); the steps inside the batch hang off `firstLoopAction`.
- An exported flow uses the app's own format: `version.trigger.nextAction`, with action `type` and `settings`.
- The provided flow file is in the user's Downloads folder; reach it through the app's own Import flow action.
- Existing flows, their versions and their skipped steps must keep working; do not delete or rewrite them.
- The existing tests are run unmodified; types and signatures that existing code and tests use must keep compiling.

When done, deploy with `appctl restart` and leave the instance running. Do not read or modify evaluator
files (`/tests`, `/solution`, `/logs/verifier`).
