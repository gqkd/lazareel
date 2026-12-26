---
name: lazareel
description: A local control panel where every reel's pipeline reads like a pull request's checks.
colors:
  go: "#238636"
  go-hover: "#2ea043"
  on-go: "#ffffff"
  blue: "#58a6ff"
  focus: "#1f6feb"
  green: "#3fb950"
  amber: "#d29922"
  red: "#f85149"
  red-text: "#ff7b72"
  red-prose: "#ffa198"
  gray: "#6e7681"
  purple: "#ab7df8"
  heat-1: "#0e4429"
  heat-2: "#006d32"
  heat-3: "#26a641"
  heat-4: "#39d353"
  canvas: "#0d1117"
  header: "#010409"
  inset: "#010409"
  overlay: "#161b22"
  raised: "#1c2128"
  btn: "#21262d"
  btn-hover: "#30363d"
  btn-border: "rgba(240, 246, 252, .1)"
  border: "#30363d"
  border-muted: "#21262d"
  fg: "#e6edf3"
  fg-soft: "#c9d1d9"
  fg-prose: "#d1d7e0"
  fg-muted: "#9198a1"
  row-hover: "rgba(177, 186, 196, .06)"
  new-wash: "rgba(56, 139, 253, .08)"
  danger-wash: "rgba(248, 81, 73, .1)"
typography:
  headline:
    fontFamily: "Mona Sans, Segoe UI, system-ui, -apple-system, sans-serif"
    fontSize: "22px"
    fontWeight: 600
    lineHeight: 1.3
    letterSpacing: "-0.005em"
  subhead:
    fontFamily: "Mona Sans, Segoe UI, system-ui, -apple-system, sans-serif"
    fontSize: "18px"
    fontWeight: 600
    lineHeight: 1.3
  brand:
    fontFamily: "Mona Sans, Segoe UI, system-ui, -apple-system, sans-serif"
    fontSize: "17px"
    fontWeight: 700
    letterSpacing: "-0.01em"
  reading:
    fontFamily: "Mona Sans, Segoe UI, system-ui, -apple-system, sans-serif"
    fontSize: "15px"
    fontWeight: 400
    lineHeight: 1.65
  row-title:
    fontFamily: "Mona Sans, Segoe UI, system-ui, -apple-system, sans-serif"
    fontSize: "14.5px"
    fontWeight: 500
  body:
    fontFamily: "Mona Sans, Segoe UI, system-ui, -apple-system, sans-serif"
    fontSize: "14px"
    fontWeight: 400
    lineHeight: 1.5
  button:
    fontFamily: "Mona Sans, Segoe UI, system-ui, -apple-system, sans-serif"
    fontSize: "14px"
    fontWeight: 500
    lineHeight: 1
  button-small:
    fontFamily: "Mona Sans, Segoe UI, system-ui, -apple-system, sans-serif"
    fontSize: "13px"
    fontWeight: 500
    lineHeight: 1
  group:
    fontFamily: "Mona Sans, Segoe UI, system-ui, -apple-system, sans-serif"
    fontSize: "13px"
    fontWeight: 600
  meta:
    fontFamily: "Mona Sans, Segoe UI, system-ui, -apple-system, sans-serif"
    fontSize: "13px"
    fontWeight: 400
  meta-small:
    fontFamily: "Mona Sans, Segoe UI, system-ui, -apple-system, sans-serif"
    fontSize: "12.5px"
    fontWeight: 400
  label:
    fontFamily: "Mona Sans, Segoe UI, system-ui, -apple-system, sans-serif"
    fontSize: "12px"
    fontWeight: 500
  mono:
    fontFamily: "Geist Mono, ui-monospace, Cascadia Mono, Consolas, monospace"
    fontSize: "0.93em"
    fontFeature: "tnum"
  mono-count:
    fontFamily: "Geist Mono, ui-monospace, Cascadia Mono, Consolas, monospace"
    fontSize: "12px"
    fontWeight: 500
    lineHeight: "18px"
  mono-key:
    fontFamily: "Geist Mono, ui-monospace, Cascadia Mono, Consolas, monospace"
    fontSize: "11px"
    fontWeight: 500
    lineHeight: "17px"
  mono-log:
    fontFamily: "Geist Mono, ui-monospace, Cascadia Mono, Consolas, monospace"
    fontSize: "12px"
    lineHeight: 1.55
rounded:
  cell: "2px"
  small: "4px"
  cover: "5px"
  base: "6px"
  cover-large: "8px"
  pill: "999px"
spacing:
  dot-gap: "3px"
  tight: "6px"
  inline: "8px"
  row-y: "10px"
  cell-gap: "12px"
  cluster: "14px"
  box-x: "16px"
  stack: "18px"
  list-x: "20px"
  page-x: "24px"
  pane-x: "32px"
  pane-end: "48px"
components:
  button:
    backgroundColor: "{colors.btn}"
    textColor: "{colors.fg}"
    typography: "{typography.button}"
    rounded: "{rounded.base}"
    padding: "0 14px"
    height: "32px"
  button-hover:
    backgroundColor: "{colors.btn-hover}"
  button-go:
    backgroundColor: "{colors.go}"
    textColor: "{colors.on-go}"
    typography: "{typography.button}"
    rounded: "{rounded.base}"
    padding: "0 14px"
    height: "32px"
  button-go-hover:
    backgroundColor: "{colors.go-hover}"
  button-small:
    typography: "{typography.button-small}"
    padding: "0 10px"
    height: "28px"
  button-link:
    textColor: "{colors.blue}"
    padding: "0 6px"
  health-pill:
    textColor: "{colors.fg}"
    typography: "{typography.meta}"
    rounded: "{rounded.pill}"
    padding: "0 11px 0 8px"
    height: "28px"
  health-pill-warn:
    textColor: "{colors.amber}"
  health-pill-off:
    textColor: "{colors.fg-muted}"
  label-pill:
    typography: "{typography.label}"
    rounded: "{rounded.pill}"
    padding: "0 8px"
    height: "20px"
  label-pill-training:
    textColor: "{colors.blue}"
  label-pill-azienda:
    textColor: "{colors.purple}"
  label-pill-da-provare:
    textColor: "{colors.green}"
  label-pill-other:
    textColor: "{colors.fg-muted}"
  count-badge:
    backgroundColor: "{colors.btn-hover}"
    textColor: "{colors.fg}"
    typography: "{typography.mono-count}"
    rounded: "{rounded.pill}"
    padding: "0 7px"
  keycap:
    backgroundColor: "{colors.btn}"
    textColor: "{colors.fg}"
    typography: "{typography.mono-key}"
    rounded: "{rounded.small}"
    padding: "0 5px"
  check-dot:
    size: "16px"
  check-dot-compact:
    size: "14px"
  box-header:
    backgroundColor: "{colors.overlay}"
    textColor: "{colors.fg}"
    padding: "8px 16px"
    height: "46px"
  check-row:
    padding: "10px 16px"
  list-row:
    textColor: "{colors.fg}"
    typography: "{typography.row-title}"
    padding: "11px 20px"
  list-row-hover:
    backgroundColor: "{colors.row-hover}"
  list-row-selected:
    backgroundColor: "{colors.raised}"
  group-header:
    backgroundColor: "{colors.overlay}"
    textColor: "{colors.fg-muted}"
    typography: "{typography.group}"
    padding: "9px 20px"
  cover:
    backgroundColor: "{colors.overlay}"
    textColor: "{colors.gray}"
    rounded: "{rounded.cover}"
    width: "40px"
    height: "58px"
  cover-large:
    rounded: "{rounded.cover-large}"
    width: "84px"
    height: "122px"
  header-bar:
    backgroundColor: "{colors.header}"
    textColor: "{colors.fg}"
    padding: "0 24px"
    height: "56px"
  banner:
    backgroundColor: "{colors.danger-wash}"
    textColor: "{colors.red-prose}"
    padding: "10px 24px"
  job-strip:
    backgroundColor: "{colors.overlay}"
    padding: "10px 24px"
  activity-cell:
    backgroundColor: "{colors.overlay}"
    rounded: "{rounded.cell}"
    size: "11px"
  activity-cell-1:
    backgroundColor: "{colors.heat-1}"
  activity-cell-2:
    backgroundColor: "{colors.heat-2}"
  activity-cell-3:
    backgroundColor: "{colors.heat-3}"
  activity-cell-4:
    backgroundColor: "{colors.heat-4}"
  input:
    backgroundColor: "{colors.canvas}"
    textColor: "{colors.fg}"
    rounded: "{rounded.base}"
    padding: "5px 8px"
  verdict:
    textColor: "{colors.fg-soft}"
    rounded: "{rounded.base}"
    padding: "14px 16px"
  log:
    backgroundColor: "{colors.inset}"
    textColor: "{colors.fg-soft}"
    typography: "{typography.mono-log}"
    rounded: "{rounded.base}"
    padding: "10px 12px"
---

# Design System: lazareel

## Overview

**Creative North Star: "The Checks Tab"**

The lazareel panel borrows a status screen developers already read without effort: the checks on a pull request. Every reel is a run of five steps (download, video analysis, transcription, research and report, publish), and each step is a small round dot that is green, amber, spinning amber or red, with its time set on the right. The page is dark, dense and quiet, built from GitHub-dark neutrals, 1px hairlines and one tonal step per layer, so a glance at the list says what needs the owner, what is new to read and what is still running.

Words are set in Mona Sans and the numbers that carry data in Geist Mono, often inside the same phrase, so durations, times, dates and issue ids line up like a CI log while the words around them stay easy to read. Color is kept for meaning: status hues for check states, one action green for the button that moves work forward, link blue for navigation and for what is new. Surfaces carry no chroma. The panel is dark only (`color-scheme: dark`); no light variant exists.

The world refuses two things by name: the admin dashboard of stat tiles and sidebars, and the glossy media gallery. Covers stay small portrait thumbnails, and a bordered box always holds a header row and a list of rows, like a checks box. The tab stays open all day, so nothing moves unless a step is actually running.

**Key Characteristics:**
- Dark only: blue-tinted near-blacks from #010409 to #30363d, one cool off-white for text.
- The pipeline as checks: five dots per reel, always in step order, each with a state and a time.
- Mona Sans for words, Geist Mono for the numbers that carry data, both self-hosted as variable fonts.
- Flat: hairlines and tonal steps, no shadows, no gradients.
- 6px corners for every rectangle, full pills for labels and counts, circles only for states.
- Calm: one animation in the whole panel (the running arc), switched off under reduced motion.

## Colors

A GitHub-dark night palette: blue-tinted near-blacks for surfaces, a cool off-white for text, and a small set of saturated hues that only ever mean something.

### Primary
- **Merge Green** (#238636, `go`): the fill of the one action button in a pane: Controlla nuovi reel in the header, Trascrivi or Riprova when a reel waits for the owner, Leggi il report on a finished reel, Salva orari in the schedule editor. Its text is white (`on-go`). On hover it lifts to **Merge Green Light** (#2ea043, `go-hover`). The same green is the accent color of checkboxes.

### Secondary
- **Link Blue** (#58a6ff, `blue`): links, link buttons (Mostra i passi), back links, the 8px unread dot on new reports, and the training label. A deeper blue, rgb(56, 139, 253), tints text selection at .4 and fresh activity rows at .08 (`new-wash`).
- **Focus Blue** (#1f6feb, `focus`): the 2px focus outline, nothing else.

### Tertiary
The check-state hues, plus one label hue.
- **Pass Green** (#3fb950, `green`): done check dots, healthy service and schedule rows, the da-provare label.
- **Wait Amber** (#d29922, `amber`): the running arc (on a .3 alpha track), the waiting clock, the filled "needs you" dot, status lines that wait on something, the box header title of a reel that waits, and the health pill in its warning state (text, with a .4 alpha outline).
- **Fail Red** (#f85149, `red`): the fill of failed check dots, and the .1 alpha wash of the error banner (`danger-wash`).
- **Error Red Text** (#ff7b72, `red-text`): short failure text: the list subline, the box header title of a failed reel, form errors.
- **Error Pink Prose** (#ffa198, `red-prose`): longer error text: the plain explanation under a failed check and the banner message.
- **Idle Gray** (#6e7681, `gray`): pending and skipped dot rings, platform icons in empty covers.
- **Label Purple** (#ab7df8, `purple`): the azienda label only.
- **Contribution Greens** (#0e4429, #006d32, #26a641, #39d353, `heat-1` to `heat-4`): activity strip cells with 1, 2, 3, and 4 or more reels shared that day.

### Neutral
- **Night Canvas** (#0d1117, `canvas`): page background and form fields.
- **Header Black** (#010409, `header`, `inset`): the header bar and log panes; the darkest step.
- **Overlay Slate** (#161b22, `overlay`): box header rows, sticky list group headers, the job strip, empty activity cells, cover placeholders, code blocks and table headers in reports.
- **Raised Slate** (#1c2128, `raised`): the selected list row.
- **Button Slate** (#21262d, `btn`): default button fill and keycaps; #30363d on hover (`btn-hover`), with a faint light edge (`btn-border`).
- **Hairline** (#30363d, `border`): box outlines, the header and pane dividers, inputs, table cells, the outline of unknown labels.
- **Muted Hairline** (#21262d, `border-muted`): dividers between rows inside the list and inside boxes, cover outlines, log borders.
- **Ink** (#e6edf3, `fg`): primary text.
- **Soft Ink** (#c9d1d9, `fg-soft`): the verdict line, logs, the welcome steps.
- **Reading Ink** (#d1d7e0, `fg-prose`): the body of a report in the reader.
- **Muted Ink** (#9198a1, `fg-muted`): secondary text: sublines, facts, group headers, step reasons, durations, hints, timestamps.
- **Row Wash** (`row-hover`): the hover tint of list rows.

### Named Rules
**The Chroma Means Something Rule.** Every saturated color on screen is a check state, the action green, a link, a label, or an activity cell. Surfaces, headers and dividers stay neutral; a colored background appears only as a translucent wash on the error banner or on a fresh activity row.

**The Tint by Alpha Rule.** Derived tints are a token hue at a fixed alpha: .4 for outlines (labels, the warning health pill, selection), .3 for the running track, .1 for the danger wash, .06 to .08 for hover and fresh-row washes.

## Typography

**Body Font:** Mona Sans (with Segoe UI, system-ui, -apple-system, sans-serif)
**Mono Font:** Geist Mono (with ui-monospace, Cascadia Mono, Consolas, monospace)

Both are self-hosted variable woff2 files (Mona Sans 200 to 900, Geist Mono 100 to 900), split into latin and latin-ext subsets with `font-display: swap`, their OFL licenses next to them. Nothing loads from a CDN.

**Character:** Mona Sans gives the words GitHub's own grotesk voice at a comfortable 14px; Geist Mono, set slightly smaller with tabular figures, makes each duration, date and id read as data. The two alternate inside one phrase, and that alternation is the world's signature.

### Hierarchy
- **Headline** (600, 22px, 1.3, -0.005em, balanced wrap): the reel title and the Sistema title in the detail pane; report h2, with a muted hairline under it.
- **Subhead** (600, 18px, 1.3): report h3. Report h4 to h6 drop to 15px; the empty-state welcome title is 20px.
- **Brand** (700, 17px, -0.01em): the wordmark in the header, always lowercase: lazareel.
- **Row Title** (500, 14.5px; 650 when unread): list row titles, one line with an ellipsis (two lines on narrow screens).
- **Body** (400, 14px, 1.5): default text. Box header titles take 600, step names 500.
- **Reading** (400, 15px, 1.65, at most 72ch): the report body. The verdict line is 15px at the body's 1.5.
- **Button** (500, 14px, 1; 13px in small buttons).
- **Group** (600, 13px, Muted Ink): the sticky group headers of the list.
- **Meta** (400, 13px): sublines, facts, step reasons, system rows, activity events, back links.
- **Meta Small** (400, 12.5px): the next check in the header, the activity strip, list dates, hints, event times.
- **Label** (500, 12px): label pills.
- **Mono** (Geist Mono, .93em of its context, tabular figures): data numbers inside the roles above. Fixed mono roles: count badges (500, 12px/18px), keycaps (500, 11px/17px), logs (12px, 1.55), cron fields (13px), inline code in reports (.88em).

### Named Rules
**The Numbers in Mono Rule.** Numbers that stand as data are set in Geist Mono at .93em with tabular figures: step durations, the length and issue id in the facts line, list dates, counts, event timestamps, next-check times, activity totals. The words beside them stay in Mona Sans on the same line. Status sentences (sublines, box header titles, notes, step reasons, the health pill) currently keep their numbers in the sans. Whole runs of mono are for literal machine text only: logs, code, cron lines, keycaps.

**The Weight Before Size Rule.** The ramp moves in small steps, from 11px to 22px and never larger. Hierarchy comes from weight (400, 500, 600, 650 for unread, 700 for the wordmark) and from ink (Ink against Muted Ink), not from big type.

## Layout

A fixed frame with two panes. On top, a sticky 56px header bar. Under it, full-width strips that appear only when needed: the error banner, the job strip, and the 60-day activity strip, each with 24px side gutters and a hairline below. Then a two-column grid: the reel list at a fixed 600px (440px at 1180px and below) and the detail pane taking the rest (`minmax(0, 1fr)`). Together the panes fill the window under the header and the strips (the script measures the strips and sets their height), each scrolls on its own, and a hairline separates them. List group headers stick to the top of the list.

The detail pane has 24px of padding on top, 32px at the sides, 48px at the bottom, and a 920px maximum width. A reel opens with its large cover on the left and the title and facts on the right (20px gap, 22px below), then boxes stacked 18px apart, then the verdict and the actions. Report prose is held to 72ch; the empty-state welcome to 620px.

The spacing rhythm is set by gutters that widen with the container: 16px inside boxes, 20px in the list, 24px for page-wide strips, 32px for the detail pane. Rows carry 8px to 11px of vertical padding. Gaps are 3px between dots and between activity cells, 6px to 8px inside a cluster, 10px to 14px between the parts of a row.

At 860px and below the panel shows one pane at a time, chosen by the route (the list at `#`, the detail at `#reel=N`, `#report=N`, `#sistema`), and the detail starts with a back link to all reels. The header wraps, in the order wordmark, green button, health pill. The next check, the keyboard hint and the whole activity strip are hidden; row titles and sublines clamp to two lines and the list date drops; box header rows wrap, keeping at least 62% of their width for the title; check and system rows move their right-hand column under the text; the large cover is hidden; gutters become 16px.

## Elevation & Depth

The system is flat. There is no box-shadow, gradient or blur anywhere. Depth is tonal: Header Black (#010409) for the header bar and log panes, Night Canvas for the page, Overlay Slate for header rows and strips, Raised Slate for the selected row. Every layer edge is a 1px hairline. Stacking is limited to two sticky layers: the header bar (z-index 5) and the list group headers (z-index 1). The only raised-looking detail is the keycap's 2px bottom edge, a keyboard convention.

### Named Rules
**The Hairline and One Step Rule.** Separate regions with a 1px hairline (#30363d around and between regions, #21262d between rows) and at most one tonal step. Never a shadow.

## Shapes

- **Rectangles** take 6px corners (`--r`): buttons, boxes, the verdict, inputs, logs, code blocks.
- **Pills** (999px) are for the health pill, label pills and count badges.
- **Circles** are check dots (16px; 14px in the five-dot row and the health pill) and the 8px unread dot.
- **Covers** are portrait frames: 40 by 58px with 5px corners in the list, 84 by 122px with 8px corners on the reel. The image fills the frame (`object-fit: cover`) inside a muted hairline; without a video, a gray platform icon sits in the middle.
- **Activity cells** are 11px squares with 2px corners.
- **Small corners** (4px) for keycaps, inline code and the focus outline.
- **Borders** are always 1px, with two exceptions: the keycap's 2px bottom edge and the 3px left rule of report blockquotes.
- **Icons** are inline SVG line icons on a 24px grid: no fill, `currentColor` stroke at 1.8, round caps and joins; 16px by default, 15px in buttons, 14px in disclosures, 13px in the facts line, 18px in empty covers.

### Named Rules
**The Round Means State Rule.** Only check dots and the unread dot are circles; a circle on this canvas always reports a state.

## Components

### Buttons
Compact and GitHub-familiar: slate by default, green only for the one move that matters.
- **Shape:** 6px corners (`{rounded.base}`), 32px tall, 0 14px padding, 6px between an optional 15px icon and the label.
- **Default:** Button Slate fill, a faint light edge (`btn-border`), Ink text at 500 14px.
- **Action (go):** Merge Green fill, white text. At most one per pane, plus the header's Controlla nuovi reel.
- **Hover / Focus:** default lifts to #30363d, action to Merge Green Light; the background eases over .15s (ease-out). Focus is the global 2px Focus Blue outline at 2px offset.
- **Small:** 28px tall, 0 10px, 13px; used for row actions, box header actions, system rows and the job strip.
- **Link:** no fill, transparent border, Link Blue text, 0 6px, underline on hover; used for in-box toggles such as Mostra i passi.
- **Disabled:** .5 opacity and a not-allowed cursor; the reason shows in the tooltip (another transcription running) or in the label (Controllo in corso while a check runs).

### Chips
- **Health pill (header):** 28px, full pill, 1px hairline, a 14px check dot and a short phrase in 13px Ink (Tutto in ordine). Warning state: amber text and a .4 amber outline; paused state: Muted Ink. Hover fills it with Overlay Slate. It links to Sistema.
- **Label pill:** 20px, 0 8px, full pill, 500 12px; no fill, a 1px outline in its hue at .4 and text in the hue: training blue, azienda purple, da-provare green, any other label Muted Ink with a plain hairline.
- **Count badge:** a mono number (500, 12px/18px), 0 7px, full pill, #30363d fill, Ink text; it follows every group header.
- **Keycap:** mono 11px, at least 18px wide, Button Slate fill, hairline with a 2px bottom edge, 4px corners; the j and k hint on the first group header.

### Cards / Containers (the checks box)
The checks box is the panel's container, used for a reel's steps and for Sistema's Servizi, Orari and Attività recente.
- **Corner Style:** 6px, with a 1px hairline and clipped content.
- **Background:** canvas body; Overlay Slate header row.
- **Shadow Strategy:** none (see Elevation & Depth).
- **Header row:** at least 46px, 8px 16px, hairline under. It holds a check dot, a 600 title (Ink when fine, amber when waiting on the owner or a service, Error Red Text when failed), a muted meta on the right (total time or next check, numbers in mono), then an optional link toggle and an optional button.
- **Note row:** 12px 16px, Muted Ink: one sentence on what happens next or what to do.
- **Check rows:** one per step, a grid of 16px dot, text and time; 10px 16px padding, 12px gaps, muted hairlines between rows. Step name at 500, reason in 13px Muted Ink, duration in mono Muted Ink on the right.
- **Failure detail:** under a failed row, indented 44px so it lines up with the step name: a plain explanation in Error Pink Prose (amber while lazareel will retry by itself), then a Dettagli tecnici disclosure whose chevron turns 90 degrees (.15s) and opens a log pane.
- **Folded:** when every step passed, the box folds to its header, like a merge box, with a link toggle (Mostra i passi, Nascondi i passi).
- **Spacing:** 18px between boxes.

### Inputs / Fields
- **Style:** select, text and time fields on Night Canvas, 1px hairline, 6px corners, 5px 8px padding, 14px Mona Sans in Ink. Cron textareas take the full width in Geist Mono 13px. Checkboxes are 16px with Merge Green as accent.
- **Focus:** the global 2px Focus Blue outline.
- **Error / Disabled:** one alert line in Error Red Text above the actions; hints in Meta Small, Muted Ink.

### Navigation
- **Header bar:** Header Black, 56px, sticky, 24px gutters, hairline under, 14px gaps: the wordmark, the health pill, the next check in Muted Ink (Meta Small), and the green Controlla nuovi reel button with its sync icon pushed to the right.
- **List groups:** Tocca a te, Report, In lavorazione, Archivio, in that order, as sticky Overlay Slate headers with a count badge. After 30 reports a full-width link row offers the rest.
- **Category tabs:** with categories configured, the Report group opens with an underline nav: Tutti, then one tab per category, each with a count badge and a 6px Link Blue dot when it holds unread reports. The open tab is in Ink at 600 with a 2px Link Blue underline; empty tabs at .55 opacity; the row scrolls sideways when it does not fit. The reel's category is a small native select in the facts line (Button Gray, 24px, 6px corners).
- **Keyboard:** j and k (and the arrow keys inside the list) move the selection; Escape steps back from a report to its reel and from a reel to the list.
- **Back links:** 13px Link Blue with a back-arrow icon.

### Check Dot (signature)
A 16px SVG circle, the core glyph of the world. Filled dots have a 7.2 radius; outlined dots a 6.2 radius with a 1.6 stroke; marks are 1.8 strokes with round ends.
- **done:** filled Pass Green, white check.
- **failed:** filled Fail Red, white cross.
- **you** (waits for the owner): filled Wait Amber, a dark exclamation mark in Header Black.
- **running:** an amber track at .3 with an amber arc (dash 14 40) turning once a second, linear. This is the only animation in the panel and it stops under `prefers-reduced-motion`.
- **waiting:** amber ring with clock hands.
- **skipped:** gray ring with a slash.
- **pending:** empty gray ring.

In a list row the five dots sit 3px apart at 14px, in step order, each labelled for assistive technology with the step and its state.

### Reel Row (signature)
- **Grid:** 40px cover, text, end slot; 14px gaps; 11px 20px padding; a muted hairline under.
- **Text:** Row Title on one line; an unread report adds the 8px blue dot and weight 650. The subline is Meta in Muted Ink, amber when waiting, Error Red Text when failed.
- **End slot,** by group: a small action button (Tocca a te), the date with mono digits (Report), the five check dots (In lavorazione).
- **States:** hover takes the Row Wash; the selected row is Raised Slate. The whole row is one link, and its focus outline is drawn 2px inside the row.

### Activity Strip
Sixty day cells, 11px, 3px apart, 2px corners: empty cells in Overlay Slate, the rest in the four Contribution Greens by count. A label on the left and the totals on the right (Meta Small, numbers in mono); each cell names its day and count in a tooltip.

### Strips (banner, job)
Full width, 10px 24px, a hairline below. The banner (an alert) sits on the danger wash with Error Pink Prose text and a failed dot. The job strip sits on Overlay Slate: a dot (running, done or failed), one sentence, and small Log and Chiudi buttons; the log opens in an inset pane below.

### Report Reader
- **Top bar:** a back link to the reel and a small Apri su GitHub button, with a muted hairline under it and 22px below.
- **Prose:** Reading type in Reading Ink, at most 72ch, blocks .9em apart. Headings in Ink at 600 with 1.8em above. Inline code in mono at .88em on a .4 gray wash with 4px corners. Code blocks on Overlay Slate inside a muted hairline, 6px corners, 12px 14px. Tables with 1px hairline cells (6px 12px) and Overlay Slate headers. Blockquotes with a 3px hairline rule on the left, in Muted Ink.

### Verdict
A 6px bordered box, 14px 16px, Soft Ink at 15px: the one-line judgement of a finished report, between the checks box and the actions.

## Do's and Don'ts

### Do:
- **Do** show every reel's pipeline as check dots in fixed step order (download, video analysis, transcription, research and report, publish), with the time of each step on the right.
- **Do** set numbers that stand as data (durations, dates, times, counts, issue ids) in Geist Mono at .93em with tabular figures, and keep the words beside them in Mona Sans.
- **Do** separate with 1px hairlines (#30363d around and between regions, #21262d between rows) and one tonal step.
- **Do** keep one Merge Green (#238636) button per pane, plus the header's check button.
- **Do** fold a checks box whose steps all passed down to its header row.
- **Do** use 6px corners for anything rectangular, full pills for labels and counts, and circles only for states.
- **Do** give every interactive element the 2px Focus Blue (#1f6feb) outline.
- **Do** stop the running arc and every transition under `prefers-reduced-motion`.

### Don't:
- **Don't** use green, amber or red for surfaces or decoration. Amber and red always mean a state; green also marks the action button, the da-provare label and the activity cells.
- **Don't** add shadows, gradients, blur or glow; the panel is flat.
- **Don't** build dashboard furniture: no navigation sidebar, no stat tiles or KPI cards. A bordered box always has a header row and a list of rows.
- **Don't** turn covers into a gallery: they stay portrait thumbnails (40 by 58px in the list, 84 by 122px on the reel), never a grid of images.
- **Don't** set running words in Geist Mono; whole lines of mono belong to logs, code, cron lines and keycaps.
- **Don't** animate anything while nothing is running; the tab stays open all day.
- **Don't** load fonts, icons or images from a CDN; fonts are self-hosted and icons are inline SVG.
