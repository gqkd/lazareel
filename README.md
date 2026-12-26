# lazareel

A local pipeline against the reel graveyard: you share an Instagram reel or a YouTube video from your phone, and a few hours later a researched report about it is waiting in a private GitHub repository.

For every link lazareel downloads the video, transcribes it, has short videos watched by Gemini (what is shown on screen: repositories, commands, slides), then runs `claude -p` to research what the video talks about: does the repository exist and match the claims, what do independent sources say, what are the alternatives, is it hype or substance, and how to try it safely. It never runs code from the projects it analyses.

```
phone (share menu)                   your PC (WSL, cron)                          GitHub
HTTP Shortcuts ── creates Issue ──▶  lazareel run                                 lazareel-vault (private)
                  with a label        1 download      yt-dlp                       2026/12/<date>_<author>_<id>/
                                      2 vision        Gemini, videos ≤ 5 min        meta.json, transcript.md/.srt,
                                      3 transcript    subtitles, Gemini or whisper  analisi_video.md, frames/,
                                      4 report        claude -p, web research       report.md
                                      5 publish       commit, comment, close Issue  INDEX.md
```

## What a report contains

Summary of what the video is really about; verified sources (for every repository, tool or link: exists, correct URL, activity, stars, license, last release, relevant issues, and what does not match the video); reviews and discussions (Reddit, Hacker News, GitHub issues, articles, for and against); alternatives; a judgement (hype or substance, maturity, risks); concrete actions; a written test plan (prerequisites, install commands from the official docs, a minimal experiment, success criteria, time); sources, each marked when it was only seen in search results or not found at all.

The label you pick on the phone sets the angle, through the overlays in `prompts/labels/`: `training` (learning path and resources), `azienda` (company use: licenses, costs, GDPR, risks, a recommendation), `da-provare` (a detailed, contained test plan), `altro` (base report). Labels live in `config.yaml`; a label without an overlay file gets the base report.

## Requirements

- Linux or WSL2 (Ubuntu) with cron; tested on WSL2 with systemd.
- [uv](https://docs.astral.sh/uv/) (Python 3.12 is installed by uv), `ffmpeg`, `git`.
- [GitHub CLI](https://cli.github.com/) logged in (`gh auth login`), and git access to your vault repository.
- [Claude Code](https://code.claude.com/) logged in (`claude`), used headless for the reports. With a subscription the reports count against its usage limits. To run them on another account, put the path of a file holding its OAuth token (for example from `claude setup-token`) in `LAZAREEL_CLAUDE_TOKEN_FILE` in `.env`; `lazareel status` and the panel's System view say which account is in use.
- A Gemini API key from [Google AI Studio](https://aistudio.google.com/apikey). The free tier works (see the limits below).
- Optional: an Android phone with [HTTP Shortcuts](https://http-shortcuts.rmy.ch/).

## Setup

```bash
git clone https://github.com/<you>/lazareel && cd lazareel
uv sync
cp config.example.yaml config.yaml     # set vault.repo, and review the rest
cp .env.example .env                   # set GEMINI_API_KEY
gh repo create <you>/lazareel-vault --private
uv run lazareel setup                  # data dir, labels in the vault, local clone of the vault
uv run lazareel cron install           # hourly collect 08-23 and at 03:00
```

Then set up the phone: [docs/android-http-shortcuts.md](docs/android-http-shortcuts.md). Without a phone, any Issue you open in the vault with a link in its body works the same.

## Commands

| Command | What it does |
|---|---|
| `lazareel run` | Collect: new Issues, download, vision, transcript, report, publish. What cron runs every hour. |
| `lazareel transcribe [--issue N]` | The heavy pass: faster-whisper on the queued videos (long videos without subtitles), or only on Issue N, then collect. The panel runs it one reel at a time; by default cron does not run it. |
| `lazareel serve [--port N]` | The control panel (below), on `panel.port` (8642) unless `--port` says otherwise. |
| `lazareel status [--events N]` | Items and their steps, whisper queue, pauses, schedule, yt-dlp version, recent events. |
| `lazareel retry <issue>` | Re-arm an Issue that failed. |
| `lazareel reprocess <issue> --from <step> [--now]` | Redo an item from a step on (for example `--from report`), reopening its Issue. |
| `lazareel pause` / `lazareel resume` | Stop and restart the automatic (cron) runs. Manual runs take `--ignore-pause`. |
| `lazareel resume-gemini` / `lazareel resume-claude` | Clear a quota or usage-limit pause before it expires. |
| `lazareel cron show` / `install` | Show or write the managed block in your crontab. |
| `lazareel classify [--all] [--apply]` | Sort the done reels into your categories (below) with one Claude call per 40 reports, no web. It shows the result; `--apply` saves it without asking again and updates the vault. `--all` also sorts again the reels Claude sorted before; the ones you chose stay. |
| `lazareel sync-vault` | Publish the categories to the vault. The panel runs it a few seconds after you change one. |
| `lazareel setup` | Data dir, labels, vault clone. |

Run them with `uv run lazareel ...` from the project directory, or with `--config /path/to/config.yaml`.

## Control panel

`uv run lazareel serve` prints an address like `http://localhost:8642/#token=...`: open it in a browser (on WSL the Windows browser works too) and keep the terminal open. The page follows `report.language` (Italian or English). It is built to stay open in a tab all day.

- **The list on the left** groups the reels by what they need: **Needs you** (a whisper transcription to start, a failure to retry), **Reports** (newest first, a blue dot on the ones you have not opened yet), **In progress** (five check dots, one per step) and **Archive** (duplicates and Issues closed by hand). Each reel shows a cover, a frame taken from its local video with ffmpeg the first time the panel needs it (`cover.jpg` in the item folder; nothing is fetched from Instagram or YouTube).
- **The reel on the right** reads like a pull request's checks: download, video analysis, transcript, research and report, publishing, each with its state, what it produced (model, web searches, transcript source) and how long it took. A failed step explains the error in plain words, with the technical details underneath. The action the reel needs sits in the header of its checks: **Transcribe**, **Retry** or **Read the report**.
- **Transcribe, one reel at a time.** Whisper is heavy, so the panel never starts it for the whole queue: each waiting reel has its own **Transcribe** button, and only one transcription runs at a time. By default nothing starts whisper by itself; `schedule.transcribe` (for example `"0 2 * * *"`) adds a nightly pass over the whole queue.
- **Read the report** opens it in the same pane, from the local clone of the vault, so it works in any browser. "Open on GitHub" is there too, but the vault is private: GitHub answers 404 to a browser that is not logged in with the account that owns it.
- **The pill at the top** says in a few words whether everything is fine (or, for example, until when Claude is paused) and opens **System**: automatic runs (pause and resume), Gemini, Claude, whisper, yt-dlp, notifications, the schedule (an editor for the usual cases and the raw cron expressions under "Advanced", validated and written to your crontab) and the recent activity.
- **Check for new reels** runs a collect now; a strip under the header follows the job, with its log.
- **Categories**, when you set them in `config.yaml` (`categories.items`, a name and one line on what goes there): the reports get one tab per category, plus All, with counts and a dot when a tab has unread reports. Claude picks the category at the end of each report, from your list only; the reel card has a menu to change it, and your choice stays when a report is redone. A reel whose category you remove from the list goes to the default one ("Da smistare"). In the vault each category is a section of `INDEX.md` and the report header names it. `lazareel classify` sorts the reels done before.
- Keyboard: `j` and `k` move through the reels, `Escape` goes back.

Open the printed link once per browser: the token is then kept by that browser, and `http://localhost:8642/` works on its own.

Turn on **Notifications** (in System) once per page load: from then on every new event (report published, whisper started or finished, a failure, a quota pause) becomes a browser notification with a short sound.

The panel listens on 127.0.0.1 only, answers only to `localhost` and `127.0.0.1` Host headers, and needs the token (stored in `<data_dir>/panel_token`) for every API call. Its fonts (Mona Sans and Geist Mono, SIL Open Font License, licenses next to the files in `src/lazareel/panel_static/fonts/`) are served by the panel itself: the page loads nothing from the internet.

## How it works

- **State:** SQLite in `<data_dir>/state.db`. Every step of every Issue is recorded: finished steps are never redone, failed ones are retried up to `retries.max_attempts`, then the Issue gets a comment with the error and the `failed` label and stays open (`lazareel retry` re-arms it). Comments carry hidden markers, so a crash never produces double comments. Locks keep runs from overlapping.
- **Download:** yt-dlp, up to 720p, caption and metadata, subtitles when YouTube has them. Carousels are processed element by element. Videos stay in `<data_dir>/items`, never in a repository.
- **Vision:** videos up to `vision.max_duration_s` (300 s) go to Gemini, which returns the transcript, a timeline of what is shown on screen tied to what is said, the entities (repositories, URLs, tools, commands) and the key frames, extracted with ffmpeg. The models of `vision.gemini_models` are tried in order on the same upload when one is out of quota or overloaded; a model whose daily quota ran out is paused until the reset. Uploads are deleted from Gemini right after.
- **Transcript:** manual subtitles first, then automatic subtitles in the original language, then Gemini's transcript; only long videos without subtitles go to faster-whisper (CPU, started from the panel, or at night if you schedule it).
- **Report:** one `claude -p` session (see below), then Python writes `report.md`. The step fails if no web call worked, so the "verified sources" cannot be invented.
- **Publish:** one commit per item in the vault, `INDEX.md` regenerated, a comment on the Issue with the link, Issue closed.

## Security and privacy

- **Untrusted content.** Captions, transcripts, on-screen text and web pages are written by strangers and may contain instructions aimed at AI agents. The prompts treat them as data, inside tags they cannot close, and the report warns when it finds such an attempt. The answer of the model is rendered by Python, which strips images and HTML (a rendered image is a network request).
- **The report session** has only WebSearch and WebFetch: no shell, no file tools, no MCP servers, no user settings, hooks, plugins, `CLAUDE.md` or memory (`claude -p --restricted` plus explicit settings), a scrubbed environment (no API keys, no GitHub token) and an empty working directory under `/tmp`. Every run checks the session setup it gets and stops if a tool or server appears that should not be there.
- **Your email.** Claude Code attaches the logged-in account's email to every session, and there is no documented way to leave it out. A `PreToolUse` hook (`lazareel.guard`) blocks any web search or fetch that contains it, its local part, the account names, the OS user name or the words in `report.private_terms`, also URL-encoded. It is a literal filter: it would not catch the email if a manipulated model encoded it (for example in base64). With `LAZAREEL_CLAUDE_TOKEN_FILE` the session runs on the token's account, but Claude Code still attaches the email of the stored login, so the hook keeps blocking that one. If you are logged in but the email cannot be read from `~/.claude.json`, the research does not start; with an API-key login (no account) it goes on, checking only the configured terms.
- **No code from analysed projects is ever run.** Nothing is cloned or installed; test plans are written for you to follow.
- **Secrets** live only in `.env` (`GEMINI_API_KEY`, optional cookies file) and in the tools' own logins. The vault must be private.
- **Gemini free tier:** Google may use what you send (the videos and their captions, which are public posts). The paid tier does not; switching is a matter of enabling billing on the key.

## Limits

- Cron runs only while WSL is running. Whatever is still open is picked up at the next run, but the night collect at 03:00 does nothing if the PC or WSL is off.
- The Gemini free tier has a small daily quota per model and frequent "high demand" errors, and failed requests count against the quota. The model chain and the pauses soften this; videos with audio fall back to whisper after repeated failures.
- `gemini-3.5-flash-lite` (first in the default chain) sometimes drifts on timestamps, which can make a key frame miss its moment. The content of the analysis is not affected.
- Instagram may start asking for a login. A cookies file of a secondary account (`LAZAREEL_COOKIES_FILE`) is supported but has not been needed so far.
- A report takes one to three minutes and uses Claude usage. `report.model` picks the model (default: the account default), and a label can have its own (`labels.items.<name>.model`): for example Opus where a decision is at stake and Sonnet, cheaper and somewhat less thorough, elsewhere.
- When the Claude account reaches a usage limit (the 5-hour one or the weekly one), reports wait until the reset time Claude reports, without spending attempts; the other steps go on.

## Keeping yt-dlp current

Instagram and YouTube change often, and an old yt-dlp is the first suspect when downloads start failing. `lazareel status` and the panel show its version and age. To update:

```bash
uv lock --upgrade-package yt-dlp && uv sync
```

## Configuration

`config.example.yaml` documents every option: paths, vault repository and allowed authors, labels with their overlays and optional report model, download resolution, whisper model, vision threshold and Gemini models, report language (`it` or `en`), model, timeout and private terms, retries, schedule, categories.

## Development

```bash
uv run pytest
```

The tests use synthetic data only and make no network calls.

## License

Apache License 2.0, see [LICENSE](LICENSE).

The fonts bundled with the control panel are not covered by it: Mona Sans and Geist Mono are licensed under the SIL Open Font License 1.1 (`src/lazareel/panel_static/fonts/OFL-MonaSans.txt` and `OFL-GeistMono.txt`).
