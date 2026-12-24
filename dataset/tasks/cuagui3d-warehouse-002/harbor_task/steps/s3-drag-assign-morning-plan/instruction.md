# Support ticket #4439

Your workspace is `/home/desktop/workspace`; `ACCESS.md` says how to build and run it. The app is already
open in the browser on the desktop. You cannot run a browser yourself and cannot reach the display
directly: you see and use the app only through the desktop helper, `python3 /opt/cua/gui.py` (screenshot,
click, drag, keys).

The request is in the "Support ticket" window on the desktop. That window is the only description of what
to change: read every page (Right arrow turns the page), including the whiteboard photo and the other
attachments.

Continue from your own code; the previous tickets stay in force.

Make the change in the workspace. Then run `npm run build`, `appctl restart`, and reload the page in the
browser (`press f5`) to see your build. Leave the app running with the build in `submission/`.

The ticket also asks you to carry out a shift plan in the app itself and to export the project from the
app. Do that with the desktop helper after your build is running; the exported file must come from the
app's Export control.

Do not read or modify evaluator files, and do not change how the app is built or served.
