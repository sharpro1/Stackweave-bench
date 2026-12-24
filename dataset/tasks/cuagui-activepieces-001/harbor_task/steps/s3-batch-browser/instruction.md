# Support ticket #AP-1855

Continue from your own code; the previous tickets stay in force. `ACCESS.md` in `/home/desktop/workspace` has the desktop rules: the only way to see or use the desktop is `python3 /opt/cua/gui.py`, and you can edit code and run its tests.

A new support ticket from Dana is open in the "Support ticket" window on the desktop, in front of the
browser. It is the only description of the request: read all its pages, including the photos.

Technical facts your work is checked against (they do not replace the tickets):
- The run-list API lists a barrier's children with `parentWaitpointId`, in dispatch order, and selects one
  with `dispatchIndex`. Filtering by `parentWaitpointId` returns only that barrier's children; an unknown
  barrier or an index with no child returns an empty page. Each child run exposes `parentRunId`,
  `parentWaitpointId` and `dispatchIndex`.
- Opening one batch shows that batch's own run — its steps, their inputs and outputs — not the batch
  step's totals. The batch step's summary fields are unchanged from the previous ticket.
- Existing flows, their versions and their skipped steps must keep working; do not delete or rewrite them.
- The existing tests are run unmodified; types and signatures that existing code and tests use must keep compiling.

When done, deploy with `appctl restart` and leave the instance running. Do not read or modify evaluator
files (`/tests`, `/solution`, `/logs/verifier`).
