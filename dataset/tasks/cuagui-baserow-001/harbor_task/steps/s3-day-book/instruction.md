# Support ticket — day boards

You maintain the depot team's Baserow instance in `/home/desktop/workspace`; read `ACCESS.md` there first.
The instance is running on the desktop and the browser is signed in as Iris. The only way to see or use the
desktop is `python3 /opt/cua/gui.py` (screenshots, mouse, keyboard, windows).

A support ticket from Iris is open in the window in front of the browser: an initial sketch, her correction
from the next day, a revised sketch, and a later follow-up message about date fields with an unknown format
value. The correction is the latest version of the day-board request, and the later message is the latest
follow-up, so read the whole thread before acting. Continue from your own code: the previous tickets stay in
force.

Three things are required:

1. make grouping by a date-only field produce one group per calendar day (UTC) instead of one per timestamp,
   for the built-in created-on and last-modified fields as well as ordinary date fields,
2. through the app's own UI, create the two boards the revised sketch shows, set their grouping and the
   date field's display options as shown, and leave them in the seeded workspace, and
3. make date fields whose stored date or time format value is unsupported fall back to ISO / 24-hour in
   display, parsing, search and contains filters, the field settings form's default values, and serialized
   field import.

Run the relevant tests from `ACCESS.md` while you work. When you are done, restart the app with
`appctl restart` and leave it running. Do not read or modify evaluator files (`/tests`, `/solution`,
`/logs/verifier`) or the instance's state directory.
