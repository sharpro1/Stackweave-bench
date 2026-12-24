# Support ticket #AP-1848

Continue from your own code; the previous tickets stay in force. `ACCESS.md` in `/home/desktop/workspace` has the desktop rules: the only way to see or use the desktop is `python3 /opt/cua/gui.py`, and you can edit code and run its tests.

A new support ticket from Dana is open in the "Support ticket" window on the desktop, in front of the
browser. It is the only description of the request: read all its pages, including the photos.

Technical facts your work is checked against (they do not replace the tickets):
- A batch step's output is a summary with `totalItems`, `batchSize`, `total`, `succeeded`, `failed`,
  `rejected`, `canceled`, `notDispatched`, `stillRunning`, `timedOut`, and while it waits `barrierId`;
  a step after the batch reads these from the batch step's output.
- Every slice runs as its own child run, carrying `parentRunId`, `parentWaitpointId` and `dispatchIndex`
  (0-based, in dispatch order), so the run detail can show one child at a time.
- A batch step whose items resolve to an empty list succeeds, starts no child run and reports zero batches.
- Existing flows, their versions and their skipped steps must keep working; do not delete or rewrite them.
- The existing tests are run unmodified; types and signatures that existing code and tests use must keep compiling.

When done, deploy with `appctl restart` and leave the instance running. Do not read or modify evaluator
files (`/tests`, `/solution`, `/logs/verifier`).
