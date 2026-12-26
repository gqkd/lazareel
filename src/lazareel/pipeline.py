"""Pipeline orchestration.

collect():   light steps for every open issue. Never runs whisper: an item that
             needs it is parked with transcribe=waiting. Caller holds collect.lock.
transcribe(): the heavy whisper pass over the waiting queue. Caller holds
             transcribe.lock. Light steps afterwards go through collect() again.
"""

from __future__ import annotations

import json
import logging
import re
import shutil
import time
from pathlib import Path
from typing import Any

from .config import Config
from .download import download
from .gh import GitHub, GhError
from .publish import MARK_DUPLICATE, MARK_FAILED, MARK_UNSUPPORTED, Vault
from .state import Item, State
from .texts import t
from .transcribe import Whisper, from_gemini, from_subtitles, needs_audio_transcript, write_no_audio
from .report import ReportError, generate_report
from .vision import VisionError, analyze, extract_frames, render_markdown
from .urls import VideoRef, find_first

log = logging.getLogger(__name__)

STEPS = ("download", "vision", "transcribe", "report", "publish")
OPEN_LIMIT = 500
LIGHT_STEPS = ("download", "vision", "report", "publish")
GEMINI_PAUSE_KEY = "gemini_pause"  # settings key: {model: until} for the models whose quota is exhausted
LABEL_LINE = re.compile(r"(?im)^\s*label\s*:\s*([A-Za-z0-9_-]+)\s*$")
PAUSE_KEY = "paused"  # "1": automatic runs (cron) skip; set from the panel or with lazareel pause
CLAUDE_PAUSE_KEY = "claude_pause"  # settings key: epoch seconds until which reports wait for the Claude usage limit
SOFT_STEPS = ("vision",)  # after max attempts the item goes on without it instead of failing
STEP_OUTPUTS = {
    "download": ("media", "info.json", "download.json"),
    "vision": ("analysis.json", "analisi_video.md", "frames"),
    "transcribe": ("transcript.json", "transcript.md", "transcript.srt"),
    "report": ("report.md", "report.json", "claude"),
    "publish": (),
}


def when(until: float, lang: str) -> str:
    """"14:05" within a day, "07:00 del 13/12" further away (the weekly Claude limit)."""
    hour = time.strftime("%H:%M", time.localtime(until))
    if until - time.time() < 20 * 3600:
        return hour
    return t(lang, "time_on_day", hour=hour, day=time.strftime("%d/%m", time.localtime(until)))


def gemini_pauses(state: State) -> dict[str, float]:
    """Models whose daily quota is exhausted, with the epoch seconds of their reset (expired pauses dropped).
    Also reads the single {"model", "until"} written before vision.gemini_models was a list."""
    try:
        raw = json.loads(state.get_setting(GEMINI_PAUSE_KEY) or "{}")
    except json.JSONDecodeError:
        return {}
    if not isinstance(raw, dict):
        return {}
    if isinstance(raw.get("model"), str) and "until" in raw:
        raw = {raw["model"]: raw["until"]}
    now = time.time()
    pauses: dict[str, float] = {}
    for model, until in raw.items():
        try:
            until = float(until)
        except (TypeError, ValueError):
            continue
        if until > now:
            pauses[str(model)] = until
    return pauses


def gemini_paused_until(state: State, model: str) -> float:
    """Epoch seconds until which this model is paused (0 if it is not)."""
    return gemini_pauses(state).get(model, 0.0)


def claude_paused_until(state: State) -> float:
    try:
        until = float(state.get_setting(CLAUDE_PAUSE_KEY) or 0)
    except ValueError:
        return 0.0
    return until if until > time.time() else 0.0


def whisper_candidates(state: State, max_attempts: int) -> list[int]:
    """Issues whisper can work on: active items whose transcribe step waits, or failed with attempts left."""
    return [
        step.issue for step in state.steps_with_status("transcribe", ("waiting", "failed"))
        if step.attempts < max_attempts
    ]


def set_gemini_pause(state: State, model: str, until: float) -> None:
    pauses = gemini_pauses(state)
    pauses[model] = until
    state.set_setting(GEMINI_PAUSE_KEY, json.dumps(pauses))


class Pipeline:
    def __init__(self, cfg: Config, state: State, gh: GitHub):
        self.cfg = cfg
        self.state = state
        self.gh = gh
        self.vault = Vault(cfg, gh)

    # helpers

    def item_dir(self, item: Item) -> Path:
        path = self.cfg.items_dir / item.key
        path.mkdir(parents=True, exist_ok=True)
        return path

    def load_download(self, item: Item) -> dict[str, Any]:
        return json.loads((self.item_dir(item) / "download.json").read_text())

    def event(self, kind: str, issue: int | None = None, **kwargs: Any) -> None:
        """Record something the user may want to hear about (the control panel turns these into notifications)."""
        message = t(self.cfg.report_language, f"ev_{kind}", issue=issue, **kwargs)
        self.state.add_event(kind, message, issue)

    def open_issues(self, raw: list[dict[str, Any]] | None = None) -> list[dict[str, Any]]:
        """Open issues lazareel should work on: allowed authors, not labelled failed."""
        allowed = set(self.cfg.allowed_authors) or {self.cfg.vault_owner}
        out = []
        for issue in raw if raw is not None else self.gh.open_issues(limit=OPEN_LIMIT):
            if (issue.get("author") or {}).get("login") not in allowed:
                continue
            if self.cfg.failed_label in {lb["name"] for lb in issue.get("labels", [])}:
                continue
            out.append(issue)
        return sorted(out, key=lambda i: i["number"])

    def pick_label(self, issue: dict[str, Any]) -> str:
        """The first known GitHub label; else a "label: <name>" line in the body (the phone shortcut writes one,
        because GitHub silently drops labels a token may not set); else the default label."""
        for lb in issue.get("labels", []):
            if lb["name"] in self.cfg.labels:
                return lb["name"]
        for match in LABEL_LINE.finditer(issue.get("body") or ""):
            if match.group(1).lower() in self.cfg.labels:
                return match.group(1).lower()
        return self.cfg.default_label

    # collect

    def collect(self) -> dict[str, int]:
        self.vault.ensure()
        stale = self.state.reset_running(list(LIGHT_STEPS), "pending")
        if stale:
            log.warning("reset %d stale running light steps", stale)
        raw = self.gh.open_issues(limit=OPEN_LIMIT)
        self.forget_closed({i["number"] for i in raw}, complete=len(raw) < OPEN_LIMIT)
        summary = {"issues": 0, "done": 0, "waiting": 0, "failed": 0}
        for issue in self.open_issues(raw):
            summary["issues"] += 1
            try:
                item = self.ingest(issue)
                if item and item.status == "active":
                    self.advance(item)
                    item = self.state.get_item(item.issue)
                    summary["done"] += item.status == "done"
                    summary["failed"] += item.status == "failed"
                    summary["waiting"] += self.state.get_step(item.issue, "transcribe").status == "waiting"
            except Exception:  # noqa: BLE001  one bad issue must not stop the others
                log.exception("issue #%s: unexpected error", issue["number"])
        try:
            self.sync_categories()  # changes made in the panel while this run held the vault
        except Exception as exc:  # noqa: BLE001  the reports are published: this can wait for the next run
            log.warning("categories not published to the vault: %s", exc)
        return summary

    def sync_categories(self, pull: bool = True) -> int:
        """Publish the categories of the state to the vault (meta.json, report header, INDEX.md) in one commit,
        and push only when something changed. Returns the number of reels changed. Caller holds collect.lock."""
        if not self.cfg.categories.enabled:
            return 0
        self.vault.ensure()
        if pull:
            self.vault.sync()
        changed = self.vault.apply_categories(self.state.items())
        self.vault.write_index()
        if self.vault.commit_and_push([*changed, "INDEX.md"], f"categories: {len(changed)} reel(s)", push_unchanged=False):
            log.info("categories published to the vault: %d reel(s) changed", len(changed))
        return len(changed)

    def forget_closed(self, open_numbers: set[int], complete: bool) -> None:
        """Items whose issue was closed by hand stop counting (and stop blocking duplicates): active ones, and the
        failed or unsupported ones the user gave up on, which would otherwise ask for attention forever."""
        if not complete:
            return
        for status in ("active", "failed", "unsupported"):
            for item in self.state.items(status):
                if item.issue not in open_numbers:
                    self.state.update_item(item.issue, status="closed")
                    log.info("issue #%s: closed on GitHub, no longer tracked", item.issue)

    def ingest(self, issue: dict[str, Any]) -> Item | None:
        number = issue["number"]
        label = self.pick_label(issue)
        item = self.state.get_item(number)
        if item and item.status == "closed":  # closed by hand, then reopened: take it up again
            log.info("issue #%s: reopened on GitHub, tracked again", number)
            if item.platform:
                self.state.reset_for_retry(number)
                item = self.state.get_item(number)
            else:
                self.state.delete_item(number)  # no video found last time: read the (edited) text again
                item = None
        if item:
            if item.status == "active" and item.label != label:
                self.state.update_item(number, label=label)
                item = self.state.get_item(number)
            return item

        ref = find_first(f"{issue.get('title') or ''}\n{issue.get('body') or ''}")
        base = {"issue": number, "issue_url": issue["url"], "issue_created_at": issue["createdAt"], "label": label}
        if not ref:
            self.state.add_item(**base, status="unsupported")
            lang = self.cfg.report_language
            body = f"{t(lang, 'unsupported', issue=number)}\n\n{MARK_UNSUPPORTED}"
            self.gh.comment_once(number, MARK_UNSUPPORTED, body)
            self.gh.add_label(number, self.cfg.failed_label)
            self.event("unsupported", number)
            log.info("issue #%s: no supported URL", number)
            return None
        log.info("issue #%s: new %s %s (label %s)", number, ref.platform, ref.video_id, label)
        return self.state.add_item(
            **base, platform=ref.platform, video_id=ref.video_id, canonical_url=ref.canonical_url
        )

    def advance(self, item: Item) -> None:
        others = self.state.same_video(item.platform, item.video_id, item.issue)
        original = next((o for o in others if o.status == "done" and o.folder), None)
        if original:
            self.close_duplicate(item, original)
            return
        if any(o.status == "active" and o.issue < item.issue for o in others):
            log.info("issue #%s: same video as an earlier open issue, waiting for it", item.issue)
            return

        for step in STEPS:
            current = self.state.get_step(item.issue, step)
            if current.status in ("done", "skipped"):
                continue
            if step == "transcribe" and current.status == "running":
                return  # whisper is working on it right now
            if step != "transcribe":
                self.state.set_step(item.issue, step, "running")
            try:
                status = getattr(self, f"_step_{step}")(item)
            except Exception as exc:  # noqa: BLE001
                if step in SOFT_STEPS and self.can_fall_back(item, exc):
                    if self.soft_fail(item, step, exc):
                        continue
                    return
                self.fail(item, step, exc)
                return
            self.state.set_step(item.issue, step, status)
            if status not in ("done", "skipped"):
                return
            item = self.state.get_item(item.issue)
        self.state.update_item(item.issue, status="done")
        log.info("issue #%s: done", item.issue)

    def _step_download(self, item: Item) -> str:
        ref = VideoRef(item.platform, "", item.video_id, item.canonical_url)
        dl = download(ref, self.item_dir(item), self.cfg)
        log.info("issue #%s: downloaded %d file(s), %ss", item.issue, len(dl["media"]), dl["duration"])
        return "done"

    def _step_vision(self, item: Item) -> str:
        dl = self.load_download(item)
        duration = dl.get("duration")
        if duration is None or duration > self.cfg.vision_max_duration_s:
            reason = "unknown_duration" if duration is None else "over_threshold"
            self.state.set_step(item.issue, "vision", "running", data={"reason": reason})
            log.info("issue #%s: no visual analysis (%s, %ss)", item.issue, reason, duration)
            return "skipped"
        paused = gemini_pauses(self.state)
        models = [m for m in self.cfg.gemini_models if m not in paused]
        if not models:
            return "waiting"  # every model is out of quota: wait for the first reset, spend no attempt
        item_dir = self.item_dir(item)
        started = time.monotonic()
        try:
            analysis, usage = analyze(
                [item_dir / m["file"] for m in dl["media"]], dl.get("caption") or "", self.cfg,
                models=models, on_quota=self.pause_model,
            )
        except VisionError as exc:
            if not exc.retry_after:
                raise
            return "waiting"  # the quota of every model left ran out now: pauses are set, no attempt spent
        usage["seconds"] = round(time.monotonic() - started, 1)
        frames = extract_frames(item_dir, dl["media"], analysis.get("key_frames") or [], self.cfg.max_frames)
        data = {"analysis": analysis, "usage": usage, "frames": frames}
        (item_dir / "analysis.json").write_text(json.dumps(data, ensure_ascii=False, indent=1))
        (item_dir / "analisi_video.md").write_text(render_markdown(data, len(dl["media"]), self.cfg.report_language))
        self.state.set_step(item.issue, "vision", "running", data={"usage": usage, "frames": len(frames)})
        log.info(
            "issue #%s: %s, %s tokens in %ss, %d entities, %d frames",
            item.issue, usage.get("model"), usage.get("total_tokens"), usage["seconds"],
            len(analysis.get("entities") or []), len(frames),
        )
        return "done"

    def _step_transcribe(self, item: Item) -> str:
        dl = self.load_download(item)
        lang = self.cfg.report_language
        if from_subtitles(self.item_dir(item), dl, lang):
            return "done"
        analysis_path = self.item_dir(item) / "analysis.json"
        if analysis_path.exists():
            analysis = json.loads(analysis_path.read_text())["analysis"]
            if from_gemini(self.item_dir(item), dl, analysis, lang):
                return "done"
        if not needs_audio_transcript(dl):
            write_no_audio(self.item_dir(item), dl, lang)
            return "done"
        if self.state.get_step(item.issue, "transcribe").status != "waiting":
            self.event("queued", item.issue)
            log.info("issue #%s: queued for whisper", item.issue)
        return "waiting"

    def _step_report(self, item: Item) -> str:
        if claude_paused_until(self.state):
            return "waiting"  # Claude usage limit: wait for the reset, spend no attempt
        try:
            info = generate_report(item, self.item_dir(item), self.load_download(item), self.cfg)
        except ReportError as exc:
            if not exc.retry_after:
                raise
            until = time.time() + exc.retry_after
            self.state.set_setting(CLAUDE_PAUSE_KEY, str(until))
            self.event("report_limit", time=when(until, self.cfg.report_language))
            log.warning("Claude usage limit, reports paused until %s: %s",
                        time.strftime("%Y-%m-%d %H:%M", time.localtime(until)), exc)
            return "waiting"
        if info.get("guard_blocked"):
            self.event("report_guard", item.issue, count=info["guard_blocked"])
        fresh = self.state.get_item(item.issue)
        if info.get("category") and not (fresh.category_manual and fresh.category in self.cfg.categories.names):
            self.state.update_item(item.issue, category=info["category"], category_manual=0)
        self.state.set_step(item.issue, "report", "running", data={"report": info})
        log.info(
            "issue #%s: report by %s, %s web call(s), %s blocked, %ss",
            item.issue, info.get("model"), info.get("web_calls"), info.get("guard_blocked"), info.get("seconds"),
        )
        return "done"

    def _step_publish(self, item: Item) -> str:
        dl = self.load_download(item)
        vision_step = self.state.get_step(item.issue, "vision")
        usage = vision_step.data.get("usage") or {}
        vision = {
            "status": vision_step.status,
            "reason": vision_step.data.get("reason"),
            "model": usage.get("model"),
            "total_tokens": usage.get("total_tokens"),
        }
        extra: dict[str, Any] = {"vision": vision}
        report = self.state.get_step(item.issue, "report").data.get("report") or {}
        if report:
            extra["report"] = {k: report.get(k) for k in ("title", "verdict", "model", "web_calls")}
        if self.cfg.categories.enabled:
            extra["category"] = self.cfg.categories.resolve(self.state.get_item(item.issue).category)
        folder = self.vault.publish(item, self.item_dir(item), dl, extra=extra)
        self.state.update_item(item.issue, folder=folder)
        self.event("published", item.issue)
        return "done"

    def pause_model(self, model: str, seconds: float) -> None:
        """A model ran out of daily quota: skip it until the reset (the next models of the chain go on)."""
        until = time.time() + seconds
        set_gemini_pause(self.state, model, until)
        self.event("vision_quota", model=model, time=when(until, self.cfg.report_language))
        log.warning("Gemini %s quota exhausted until %s", model, time.strftime("%Y-%m-%d %H:%M", time.localtime(until)))

    def close_duplicate(self, item: Item, original: Item) -> None:
        lang = self.cfg.report_language
        url = self.vault.report_url(original.folder)
        body = f"{t(lang, 'duplicate', other=original.issue, url=url)}\n\n{MARK_DUPLICATE}"
        self.gh.comment_once(item.issue, MARK_DUPLICATE, body)
        self.gh.close(item.issue)
        self.state.update_item(item.issue, status="duplicate", duplicate_of=original.issue)
        self.event("duplicate", item.issue, other=original.issue)
        log.info("issue #%s: duplicate of #%s, closed", item.issue, original.issue)

    def can_fall_back(self, item: Item, exc: Exception) -> bool:
        """Going on without vision makes sense only for a temporary error and when whisper has audio to work on.
        A permanent error (bad key, bad model, rejected file) or a silent video takes the normal failure path."""
        if not getattr(exc, "transient", False):
            return False
        try:
            return needs_audio_transcript(self.load_download(item))
        except (OSError, ValueError):
            return False

    def soft_fail(self, item: Item, step: str, exc: Exception) -> bool:
        """Count a failed attempt of an optional step. True once it is given up (marked skipped)."""
        error = f"{type(exc).__name__}: {exc}"[:2000]
        current = self.state.set_step(item.issue, step, "failed", error=error, add_attempt=True)
        log.error("issue #%s: step %s failed (attempt %d): %s", item.issue, step, current.attempts, error)
        if current.attempts < self.cfg.max_attempts:
            return False
        self.state.set_step(item.issue, step, "skipped", error=error, data={"reason": "error"})
        self.event(f"{step}_skipped", item.issue)
        return True

    def fail(self, item: Item, step: str, exc: Exception) -> None:
        error = f"{type(exc).__name__}: {exc}"[:2000]
        current = self.state.set_step(item.issue, step, "failed", error=error, add_attempt=True)
        log.error("issue #%s: step %s failed (attempt %d): %s", item.issue, step, current.attempts, error)
        if current.attempts < self.cfg.max_attempts:
            return
        self.state.update_item(item.issue, status="failed")
        fresh = self.state.get_item(item.issue)
        if fresh.failure_commented:
            return
        lang = self.cfg.report_language
        body = t(lang, "failed", step=step, attempts=current.attempts, error=error[:1500], issue=item.issue)
        try:
            self.gh.comment(item.issue, f"{body}\n\n{MARK_FAILED}")
            self.gh.add_label(item.issue, self.cfg.failed_label)
            self.state.update_item(item.issue, failure_commented=1)
        except GhError as gh_exc:
            log.error("issue #%s: could not report failure on GitHub: %s", item.issue, gh_exc)
        self.event("step_failed", item.issue, step=step)

    # heavy pass

    def whisper_queue(self) -> list[Item]:
        open_numbers = {i["number"] for i in self.open_issues()}
        return [self.state.get_item(n) for n in whisper_candidates(self.state, self.cfg.max_attempts) if n in open_numbers]

    def transcribe(self, issues: set[int] | None = None) -> int:
        """Whisper over the queue, or only over the given issues (the panel sends one reel at a time)."""
        stale = self.state.reset_running(["transcribe"], "waiting")
        if stale:
            log.warning("reset %d stale running transcriptions", stale)
        queue = [i for i in self.whisper_queue() if issues is None or i.issue in issues]
        if not queue:
            log.info("whisper queue empty%s", "" if issues is None else f" for issue(s) {sorted(issues)}")
            return 0
        audio = sum((self.load_download(i).get("duration") or 0) for i in queue)
        self.event("whisper_started", n=len(queue), minutes=audio / 60)
        log.info("whisper: %d item(s), %.0fs of audio", len(queue), audio)
        whisper = Whisper(self.cfg.whisper_model, self.cfg.whisper_compute_type, self.cfg.whisper_threads)
        done = 0
        for item in queue:
            self.state.set_step(item.issue, "transcribe", "running")
            started = time.monotonic()
            try:
                whisper.transcribe_item(self.item_dir(item), self.load_download(item), self.cfg.report_language)
            except Exception as exc:  # noqa: BLE001
                self.fail(item, "transcribe", exc)
                continue
            seconds = round(time.monotonic() - started, 1)
            self.state.set_step(item.issue, "transcribe", "done", data={"seconds": seconds})
            log.info("issue #%s: whisper done in %ss", item.issue, seconds)
            done += 1
        self.event("whisper_finished", done=done, n=len(queue))
        return done

    # reprocess

    def retry(self, issue: int) -> bool:
        """Re-arm an item that failed (or whose link was unsupported) and drop the failed label from its Issue."""
        item = self.state.get_item(issue)
        if not item:
            return False
        if not item.platform:
            self.state.delete_item(issue)  # no video found: re-ingest from the (edited) issue text
        else:
            self.state.reset_for_retry(issue)
        try:
            self.gh.remove_label(issue, self.cfg.failed_label)
        except GhError as exc:
            log.debug("remove label: %s", exc)
        log.info("issue #%s: re-armed", issue)
        return True

    def reprocess(self, issue: int, from_step: str) -> None:
        """Redo an item from a step on: drop that step's outputs and the later ones, reopen the issue."""
        item = self.state.get_item(issue)
        if not item or not item.platform:
            raise ValueError(f"issue #{issue} has no video to reprocess")
        steps = list(STEPS[STEPS.index(from_step):])
        item_dir = self.item_dir(item)
        for step in steps:
            for name in STEP_OUTPUTS[step]:
                path = item_dir / name
                if path.is_dir():
                    shutil.rmtree(path)
                elif path.exists():
                    path.unlink()
        self.state.reset_steps(issue, steps)
        self.state.update_item(issue, status="active", failure_commented=0, runs=item.runs + 1)
        self.gh.reopen(issue)
        try:
            self.gh.remove_label(issue, self.cfg.failed_label)
        except GhError:
            pass
        self.event("reprocess", issue, step=from_step)
        log.info("issue #%s: reset from %s (run %d)", issue, from_step, item.runs + 1)

