---
version: 1
slug: "src-lazareel-panel-static-index-html"
primary_target: "src/lazareel/panel_static/index.html"
related_targets: ["src/lazareel/panel_static/panel.js","src/lazareel/panel_static/panel.css"]
---

# Surface: control panel (`lazareel serve`)

Mode: Operate, with a Read pane for the reports.
Audience and job: the owner of a lazareel install (or someone who just cloned it), tab kept open all day; two equal jobs, reading reports and unblocking reels (whisper per reel, retry, pauses, schedule).
Constraints: vanilla HTML/CSS/JS, CSP `script-src 'self'`, no external assets (fonts self-hosted), Italian first and English, all server text rendered as text. Avoid: too much text, a marketing-site look.
Unresolved: none.

## Direction contract

THESIS: every reel is a pipeline read like a pull request's checks: green, running, waiting, failed, each with its time. It refuses the admin dashboard of boxes and sidebars and the glossy media gallery.

OWN-WORLD: GitHub-dark canvas #0d1117, header #010409, overlays #161b22, hairline borders #30363d; status green #3fb950, amber #d29922, red #f85149, link blue #58a6ff, action green #238636. Mona Sans for words, Geist Mono for numbers, times, issue ids. Round check dots, pill labels, bordered check boxes with a header row.

STORY: the visitor sees at once what needs them, what is new to read, what is running and whether services are healthy; they transcribe or retry from the row, open a reel to read its checks and errors, and read the report in the same window.

FIRST VIEWPORT: black header with lazareel, the health pill (opens Sistema), next check in mono and the green Controlla nuovi reel button; a 60-day activity strip; left 600px list grouped Tocca a te, Report, In lavorazione with covers, titles and five check dots or the action; right the selected reel: title, label and facts, the checks box with durations, verdict, Leggi il report.

FORM: safer-register lineup, grounded candidate 3 of 3 ("Controlli come in CI"); seed:3c843a1d6ba43496.

FINISH: unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, DESIGN.md, and every shipping raster carrying its provenance
