# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

- The owner of a lazareel install: one person who shares Instagram reels and YouTube videos from an Android phone (each share becomes a GitHub Issue in a private vault repository) and wants a researched report on each one. lazareel runs on their own PC (Linux or WSL2, with cron).
- The repository is public (Apache-2.0), so that person may be anyone who cloned it and set it up. The control panel must explain itself to someone opening it for the first time, not only to its author.
- The panel is kept open in a browser tab on the PC while they work: an always-on companion, glanced at between other tasks, with browser notifications when something changes.

## Product Purpose

lazareel turns a pile of saved reels into reports. For each shared link it downloads the video, has short videos watched by Gemini, transcribes it (subtitles, Gemini, or local whisper), researches it with `claude -p` (does the repository exist and match the claims, what independent sources say, alternatives, hype or substance, how to try it safely), publishes the report to the vault and closes the Issue.

The control panel (`lazareel serve`) has two jobs of equal weight:

1. Reading: the reports, newest first, readable inside the panel (the vault is private, and GitHub answers 404 to a browser that is not logged in).
2. Unblocking: start whisper for one reel, retry a failed one, see what is waiting and why (usage limits, errors, queue), check for new reels now, pause the automatic work, change the schedule, turn notifications on.

Success: with the tab open, the user knows at a glance whether anything needs them, what is new to read, and whether the machinery is healthy, without reading paragraphs.

## Positioning

Everything runs locally on the user's own accounts (Claude subscription, Gemini free tier, GitHub); videos never leave the PC, and code from the analysed projects is never run.

## Operating Context

- Phone: a share-menu shortcut creates an Issue with a label (by default training, azienda, da-provare, altro; configurable). The label sets the angle of the report.
- PC: cron runs `lazareel run` hourly (default 08-23 and 03:00). Whisper runs only when started from the panel by default, because it keeps the PC busy for minutes.
- Panel: Python stdlib HTTP server on 127.0.0.1 (default port 8642), opened through a link carrying a token; the token is then kept per browser. Windows browsers reach it through WSL.
- External limits create states the panel must show: Claude usage limits (five-hour and weekly, with a reset time), Gemini quotas, failed downloads, a maximum number of attempts per step (default 3).
- Every reel goes through five steps: download, video analysis (only videos up to 5 minutes), transcription, research and report, publish. A reel can be waiting (queue, usage pause, whisper), running, done, failed, unsupported (no valid link), a duplicate, or closed by hand.

## Capabilities and Constraints

- Vanilla HTML, CSS and JavaScript, no framework, no build step, no external assets (no CDN fonts, scripts or images). CSP `script-src 'self'`: no inline scripts, no eval. Rendering through DOM and textContent only; external links http/https only.
- API protected by a token header and a Host check. Actions: check for new reels, transcribe one reel at a time, retry, pause and resume, save the schedule (writes the real crontab), read a report from the local vault clone.
- Only one job runs at a time.
- Italian first, English second (`report.language`); every UI string exists in both.
- Untrusted content: transcripts, captions and report text come from videos and the web. They are shown as data, never as HTML.
- Each reel has a cover: a frame taken with ffmpeg from the local video the first time the panel needs it; a reel without a video shows its platform icon. Nothing is fetched from Instagram or YouTube for it.

## Brand Commitments

- Name: lazareel, always lowercase. No logo or visual identity exists yet.
- Voice: plain words and short sentences. Italian text uses commas or separate sentences, never em or en dashes.

## Evidence on Hand

- Real reports in the local vault clone; synthetic demo data for screenshots.
- No testimonials, user counts or metrics exist, and none may be invented.

## Product Principles

1. What needs the user comes first, then what is new to read, then what is running. Health in one glance, details on demand.
2. Say it once: each fact lives in one place, where it acts.
3. Calm when idle: the tab stays open all day, so nothing moves or asks for attention unless something changed.
4. Self-explaining for a newcomer, quick for the owner: plain labels, explanations one click away.
5. Content from videos and the web is always data, never trusted markup.
