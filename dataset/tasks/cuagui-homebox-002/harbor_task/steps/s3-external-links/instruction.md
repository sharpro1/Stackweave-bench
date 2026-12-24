# Support ticket — manuals and warranties on the web

You maintain the household inventory in `/home/desktop/workspace` (HomeBox: one Go server with an
embedded Nuxt UI); read `ACCESS.md` there first. The app is open in the browser on the desktop,
signed in as Riley, and the only way to see or use the desktop is the helper
`python3 /opt/cua/gui.py` (screenshots, mouse, keyboard). You can also edit code, run the tests and
use the terminal.

A support ticket from Riley is open in the "Support ticket" window on the desktop, in front of the
browser. It is the only description of the request: read all of its pages (Right arrow for the
next page), including the screenshots, and do what it asks.

Build and restart the app with `appctl restart`; it is served at `http://127.0.0.1:7745/`. Add the
links through the app's UI, as the ticket asks, and leave the app running when you are done. Keep the
label tree, the tag chips and the fractional pantry amounts from the earlier tickets working. Do not
read or modify evaluator files (`/tests`, `/solution`, `/logs/verifier`).
