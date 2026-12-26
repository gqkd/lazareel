"""Local control panel: `lazareel serve`, a page on http://127.0.0.1:<port>.

It shows the reels (each with a card of its steps), the recent events (as browser notifications with a sound), the
pauses and the schedule, and it can start a collect, transcribe one reel with whisper, retry an issue, pause the
automatic runs and edit the schedule.

Safety: the server listens on 127.0.0.1 only and answers only when the Host header is localhost or 127.0.0.1 with
its port (against DNS rebinding). Every API call needs the token (a header, so other sites cannot forge it), and
actions are POST requests. Jobs run as `lazareel` subprocesses, so the usual locks apply. Text that comes from
outside (titles, errors, events) is sent as JSON and the page renders it as text, never as HTML.
"""

from __future__ import annotations

import hmac
import json
import logging
import re
import secrets
import shutil
import subprocess
import sys
import threading
import time
from dataclasses import dataclass
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Callable
from urllib.parse import parse_qs, urlparse

from . import cron
from .config import Config
from .download import ytdlp_version
from .gh import GitHub
from .pipeline import (
    CLAUDE_PAUSE_KEY, GEMINI_PAUSE_KEY, PAUSE_KEY, STEPS, Pipeline, claude_paused_until, gemini_pauses,
    whisper_candidates,
)
from .publish import Vault
from .state import Item, State, Step

log = logging.getLogger(__name__)

STATIC = Path(__file__).resolve().parent / "panel_static"
MAX_BODY = 16_384
MAX_REPORT = 1_000_000  # characters of report.md sent to the page
JOBS = ("collect", "transcribe")
SOURCE_URL = ("https://www.instagram.com/", "https://www.youtube.com/", "https://youtu.be/")


def job_args(name: str, issue: int | None = None) -> list[str]:
    if name == "collect":
        return ["run", "--ignore-pause"]
    return ["transcribe", "--ignore-pause", "--issue", str(issue)]
COVER_WIDTH = 360  # px: a frame of the local video shown as the reel's cover
FONT_NAME = re.compile(r"^[a-z0-9-]+\.woff2$")
HEADERS = {
    "Content-Security-Policy": (
        # img-src blob: the page fetches covers with the token header and shows them as blob URLs
        "default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; img-src 'self' blob:; "
        "font-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"
    ),
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    "Cache-Control": "no-store",
}


def load_token(path: Path) -> str:
    if path.exists():
        token = path.read_text().strip()
        if len(token) >= 32:
            return token
    token = secrets.token_urlsafe(32)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(token)
    path.chmod(0o600)
    return token


@dataclass
class Job:
    name: str
    proc: subprocess.Popen
    log_path: Path
    started: float
    issue: int | None = None

    def status(self) -> dict[str, Any]:
        code = self.proc.poll()
        return {"name": self.name, "running": code is None, "exit_code": code, "started": self.started,
                "issue": self.issue}


def read_json(path: Path, cache: dict[Path, tuple[float, Any]]) -> Any:
    """A small JSON file of an item, re-read only when it changes (the page polls every few seconds)."""
    try:
        mtime = path.stat().st_mtime
    except OSError:
        return None
    hit = cache.get(path)
    if hit and hit[0] == mtime:
        return hit[1]
    try:
        data = json.loads(path.read_text())
    except (OSError, ValueError):
        data = None
    cache[path] = (mtime, data)
    return data


def launch(cfg: Config, name: str, args: list[str], log_path: Path) -> subprocess.Popen:
    """Start `lazareel <args>` with the same interpreter and config."""
    exe = Path(sys.executable).with_name("lazareel")
    cmd = [str(exe)] if exe.exists() else [sys.executable, "-c", "import lazareel; lazareel.main()"]
    out = open(log_path, "w")  # noqa: SIM115  the child owns it
    return subprocess.Popen(
        [*cmd, "--config", str(cfg.config_path), *args], cwd=cfg.project_dir, stdout=out,
        stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, start_new_session=True,
    )


class Panel:
    def __init__(
        self, cfg: Config, port: int, launcher: Callable[..., subprocess.Popen] = launch,
        install_cron: Callable[[Config, Any], Any] = cron.install,
        github: Callable[[str], Any] = GitHub,
    ):
        self.cfg = cfg
        self.port = port
        self.token = load_token(cfg.data_dir / "panel_token")
        self.launcher = launcher
        self.install_cron = install_cron
        self.github = github
        self.jobs: dict[str, Job] = {}
        self.lock = threading.Lock()
        self.vault = Vault(cfg, None)
        self.cache: dict[Path, tuple[float, Any]] = {}
        self.covers = threading.Semaphore(2)  # at most two ffmpeg at once when the page asks for many covers
        self.sync_delay = 5.0  # seconds: category changes made in a row go to the vault in one commit
        self.sync_timer: threading.Timer | None = None
        self.sync_proc: subprocess.Popen | None = None
        self.cover_failed: set[tuple[str, float]] = set()  # (item key, download.json mtime): not retried

    # data

    def state(self) -> State:
        return State(self.cfg.db_path)  # one connection per request: sqlite objects stay in their thread

    def step_view(self, name: str, step: Step | None, item_dir: Path | None) -> dict[str, Any]:
        """What the reel card shows for one step: status, attempts, last error and the facts worth reading."""
        if step is None:
            return {"status": "pending", "attempts": 0}
        data = step.data or {}
        view: dict[str, Any] = {"status": step.status, "attempts": step.attempts,
                                "error": (step.last_error or "")[:1500] or None}
        if name == "download" and item_dir:
            dl = read_json(item_dir / "download.json", self.cache) or {}
            view.update(duration=dl.get("duration"), parts=len(dl.get("media") or []) or None,
                        author=dl.get("author_handle"))
        elif name == "vision":
            usage = data.get("usage") or {}
            view.update(reason=data.get("reason"), model=usage.get("model"), tokens=usage.get("total_tokens"),
                        seconds=usage.get("seconds"), frames=data.get("frames"))
        elif name == "transcribe":
            transcript = read_json(item_dir / "transcript.json", self.cache) if item_dir else None
            transcript = transcript or {}
            view.update(source=transcript.get("source"), language=transcript.get("language"),
                        seconds=data.get("seconds"))
        elif name == "report":
            info = data.get("report") or {}
            view.update(model=info.get("model"), web_calls=info.get("web_calls"),
                        web_failed=info.get("web_failed"), guard_blocked=info.get("guard_blocked"),
                        seconds=info.get("seconds"))
        return view

    def item_view(self, item: Item, steps: dict[str, Step], can_transcribe: bool) -> dict[str, Any]:
        report = (steps["report"].data or {}).get("report", {}) if "report" in steps else {}
        item_dir = self.cfg.items_dir / item.key if item.platform else None
        source = item.canonical_url or ""
        return {
            "issue": item.issue,
            "issue_url": item.issue_url if str(item.issue_url or "").startswith("https://github.com/") else None,
            "created": item.issue_created_at,
            "label": item.label,
            "platform": item.platform,
            "video_id": item.video_id,
            "source_url": source if source.startswith(SOURCE_URL) else None,
            "status": item.status,
            "duplicate_of": item.duplicate_of,
            "runs": item.runs,
            "steps": {name: self.step_view(name, steps.get(name), item_dir) for name in STEPS},
            "title": report.get("title"),
            "verdict": report.get("verdict"),
            "report_url": self.vault.report_url(item.folder) if item.folder else None,
            "can_transcribe": can_transcribe,
            "category": self.cfg.categories.resolve(item.category),
            "category_manual": item.category_manual,
        }

    def snapshot(self) -> dict[str, Any]:
        state = self.state()
        try:
            whisper = set(whisper_candidates(state, self.cfg.max_attempts))
            items = [
                self.item_view(item, state.steps_for(item.issue), item.issue in whisper)
                for item in sorted(state.items(), key=lambda i: i.issue, reverse=True)
            ]
            schedule, source = cron.effective_schedule(self.cfg, state)
            now = time.time()
            version, age = ytdlp_version()
            last = state.recent_events(limit=1)
            with self.lock:
                jobs = {name: job.status() for name, job in self.jobs.items()}
            return {
                "lang": self.cfg.report_language,
                "items": items,
                "whisper_queue": len(whisper),
                "transcribing": [i["issue"] for i in items if i["steps"]["transcribe"]["status"] == "running"],
                "max_attempts": self.cfg.max_attempts,
                "vision_max_s": self.cfg.vision_max_duration_s,
                "paused": state.get_setting(PAUSE_KEY) == "1",
                "gemini_models": [
                    {"model": m, "paused_until": gemini_pauses(state).get(m)} for m in self.cfg.gemini_models
                ],
                "claude_paused_until": claude_paused_until(state) or None,
                "categories": (
                    {"names": list(self.cfg.categories.names), "default": self.cfg.categories.default,
                     "descriptions": {n: d for n, d in self.cfg.categories.items if d}}
                    if self.cfg.categories.enabled else None
                ),
                "claude_account": self.cfg.claude_token_file.stem if self.cfg.claude_token_file else None,
                "schedule": schedule,
                "schedule_source": source,
                "next_runs": {job: cron.next_run(exprs, now) for job, exprs in schedule.items()},
                "ytdlp": {"version": version, "age_days": age},
                "jobs": jobs,
                "last_event_id": last[0]["id"] if last else 0,
                "now": now,
            }
        finally:
            state.close()

    def report(self, issue: int) -> tuple[int, dict[str, Any]]:
        """report.md of an item, read from the local clone of the vault (the vault is private: GitHub answers 404
        to a browser that is not logged in with an account that can see it)."""
        state = self.state()
        try:
            item = state.get_item(issue)
        finally:
            state.close()
        if not item or not item.folder:
            return 404, {"error": "no report for this reel yet"}
        base = self.cfg.vault_dir.resolve()
        path = (base / item.folder / "report.md").resolve()
        github_url = self.vault.report_url(item.folder)
        if base not in path.parents or not path.is_file():
            return 404, {"error": "report not in the local vault clone", "github_url": github_url}
        text = path.read_text(errors="replace")
        return 200, {"issue": issue, "markdown": text[:MAX_REPORT], "truncated": len(text) > MAX_REPORT,
                     "github_url": github_url}

    def cover(self, issue: int) -> bytes | None:
        """A JPEG frame of the item's local video (item_dir/cover.jpg), made with ffmpeg the first time it is asked
        for. None when the item has no downloaded video or ffmpeg cannot read it."""
        state = self.state()
        try:
            item = state.get_item(issue)
        finally:
            state.close()
        if not item or not item.platform:
            return None
        base = self.cfg.items_dir.resolve()
        item_dir = (base / item.key).resolve()
        if base not in item_dir.parents:
            return None
        path = item_dir / "cover.jpg"
        if path.is_file():
            return path.read_bytes()
        info_path = item_dir / "download.json"
        try:
            failed_key = (item.key, info_path.stat().st_mtime)
        except OSError:
            return None  # not downloaded yet
        if failed_key in self.cover_failed or not shutil.which("ffmpeg"):
            return None
        media = ((read_json(info_path, self.cache) or {}).get("media") or [{}])[0]
        video = (item_dir / str(media.get("file") or "")).resolve()
        if item_dir not in video.parents or not video.is_file():
            self.cover_failed.add(failed_key)
            return None
        duration = float(media.get("duration") or 0)
        at = min(max(duration * 0.15, 1.0), max(duration - 0.5, 0.0)) if duration else 0.0
        tmp = item_dir / "cover.tmp.jpg"
        with self.covers:
            if path.is_file():  # made by another request while this one waited
                return path.read_bytes()
            proc = subprocess.run(
                ["ffmpeg", "-v", "error", "-y", "-ss", f"{at:.2f}", "-i", str(video), "-frames:v", "1",
                 "-vf", f"thumbnail=30,scale='min({COVER_WIDTH},iw)':-2", "-q:v", "4", str(tmp)],
                capture_output=True, text=True, timeout=60,
            )
            if proc.returncode != 0 or not tmp.is_file():
                log.warning("panel: cover of #%s failed: %s", issue, proc.stderr.strip()[:200])
                tmp.unlink(missing_ok=True)
                self.cover_failed.add(failed_key)
                return None
            tmp.replace(path)
        return path.read_bytes()

    def events(self, after: int, limit: int = 100) -> list[dict[str, Any]]:
        state = self.state()
        try:
            rows = state.recent_events(limit=limit, after_id=after)
        finally:
            state.close()
        return [{k: row[k] for k in ("id", "ts", "kind", "issue", "message")} for row in reversed(rows)]

    def job_log(self, name: str) -> str:
        with self.lock:
            job = self.jobs.get(name)
        if not job or not job.log_path.exists():
            return ""
        return "\n".join(job.log_path.read_text(errors="replace").splitlines()[-200:])

    # actions

    def start(self, name: str, issue: int | None = None) -> tuple[int, dict[str, Any]]:
        with self.lock:
            job = self.jobs.get(name)
            if job and job.proc.poll() is None:
                return 409, {"error": f"{name} is already running", "busy": name}
            log_path = self.cfg.logs_dir / f"panel-{name}.log"
            log_path.parent.mkdir(parents=True, exist_ok=True)
            proc = self.launcher(self.cfg, name, job_args(name, issue), log_path)
            self.jobs[name] = Job(name, proc, log_path, time.time(), issue)
        log.info("panel: started %s%s (pid %s)", name, f" #{issue}" if issue else "", proc.pid)
        return 202, {"started": name, "issue": issue}

    def schedule_sync(self) -> None:
        """Publish the categories to the vault a few seconds after the last change (lazareel sync-vault)."""
        with self.lock:
            if self.sync_timer:
                self.sync_timer.cancel()
            self.sync_timer = threading.Timer(self.sync_delay, self.run_sync)
            self.sync_timer.daemon = True
            self.sync_timer.start()

    def run_sync(self) -> None:
        with self.lock:
            if self.sync_proc and self.sync_proc.poll() is None:  # one at a time: try again when it is done
                self.sync_timer = threading.Timer(self.sync_delay, self.run_sync)
                self.sync_timer.daemon = True
                self.sync_timer.start()
                return
            log_path = self.cfg.logs_dir / "panel-sync.log"
            log_path.parent.mkdir(parents=True, exist_ok=True)
            self.sync_proc = self.launcher(self.cfg, "sync", ["sync-vault"], log_path)
            self.sync_timer = None
        log.info("panel: publishing the categories to the vault (pid %s)", self.sync_proc.pid)

    def action(self, body: dict[str, Any]) -> tuple[int, dict[str, Any]]:
        action = body.get("action")
        if action == "collect":
            return self.start("collect")
        state = self.state()
        try:
            if action == "transcribe":
                issue = body.get("issue")
                if not isinstance(issue, int) or isinstance(issue, bool) or not state.get_item(issue):
                    return 400, {"error": "unknown issue"}
                if issue not in whisper_candidates(state, self.cfg.max_attempts):
                    return 409, {"error": "this reel is not waiting for whisper"}
                if state.steps_with_status("transcribe", ("running",)):
                    return 409, {"error": "a transcription is already running", "busy": "transcribe"}
                return self.start("transcribe", issue)
            if action == "retry":
                issue = body.get("issue")
                if not isinstance(issue, int) or isinstance(issue, bool) or not state.get_item(issue):
                    return 400, {"error": "unknown issue"}
                Pipeline(self.cfg, state, self.github(self.cfg.vault_repo)).retry(issue)
                return 200, {"retried": issue}
            if action == "set_category":
                issue, name = body.get("issue"), body.get("category")
                item = state.get_item(issue) if isinstance(issue, int) and not isinstance(issue, bool) else None
                if not item or item.status != "done":
                    return 400, {"error": "unknown issue, or its report is not done"}
                if not self.cfg.categories.enabled or name not in self.cfg.categories.names:
                    return 400, {"error": "unknown category"}
                state.update_item(issue, category=name, category_manual=1)
                self.schedule_sync()
                return 200, {"category": name}
            if action in ("pause", "resume"):
                state.set_setting(PAUSE_KEY, "1" if action == "pause" else "0")
                return 200, {"paused": action == "pause"}
            if action == "resume_gemini":
                state.set_setting(GEMINI_PAUSE_KEY, "{}")
                return 200, {}
            if action == "resume_claude":
                state.set_setting(CLAUDE_PAUSE_KEY, "0")
                return 200, {}
            if action in ("schedule", "schedule_reset"):
                if action == "schedule":
                    try:
                        schedule = cron.validate_schedule(body.get("schedule"))
                    except ValueError as exc:
                        return 400, {"error": str(exc)}
                    state.set_setting(cron.SCHEDULE_KEY, json.dumps(schedule))
                else:
                    state.set_setting(cron.SCHEDULE_KEY, "")
                try:
                    self.install_cron(self.cfg, state)
                except (OSError, subprocess.CalledProcessError) as exc:
                    return 500, {"error": f"crontab not updated: {exc}"}
                return 200, {"schedule": cron.effective_schedule(self.cfg, state)[0]}
            return 400, {"error": "unknown action"}
        finally:
            state.close()


def make_handler(panel: Panel) -> type[BaseHTTPRequestHandler]:
    class Handler(BaseHTTPRequestHandler):
        server_version = "lazareel"
        sys_version = ""

        def log_message(self, fmt: str, *args: Any) -> None:
            log.debug("panel: " + fmt, *args)

        def send(self, code: int, body: bytes, ctype: str) -> None:
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            for key, value in HEADERS.items():
                self.send_header(key, value)
            self.end_headers()
            self.wfile.write(body)

        def json(self, code: int, data: Any) -> None:
            self.send(code, json.dumps(data, ensure_ascii=False).encode(), "application/json; charset=utf-8")

        def allowed(self, api: bool) -> bool:
            if self.headers.get("Host", "") not in {f"127.0.0.1:{panel.port}", f"localhost:{panel.port}"}:
                self.json(403, {"error": "bad host"})
                return False
            if api and not hmac.compare_digest(self.headers.get("X-Lazareel-Token", ""), panel.token):
                self.json(403, {"error": "bad token"})
                return False
            return True

        def do_GET(self) -> None:  # noqa: N802
            url = urlparse(self.path)
            static = {"/": ("index.html", "text/html; charset=utf-8"), "/panel.js": ("panel.js", "text/javascript"),
                      "/panel.css": ("panel.css", "text/css")}
            if url.path in static:
                if not self.allowed(api=False):
                    return
                name, ctype = static[url.path]
                return self.send(200, (STATIC / name).read_bytes(), ctype)
            if url.path.startswith("/fonts/"):
                if not self.allowed(api=False):
                    return
                name = url.path.removeprefix("/fonts/")
                if not FONT_NAME.match(name) or not (STATIC / "fonts" / name).is_file():
                    return self.json(404, {"error": "not found"})
                return self.send(200, (STATIC / "fonts" / name).read_bytes(), "font/woff2")
            if not self.allowed(api=True):
                return
            query = parse_qs(url.query)
            if url.path == "/api/state":
                return self.json(200, panel.snapshot())
            if url.path == "/api/events":
                try:
                    after = int(query.get("after", ["0"])[0])
                except ValueError:
                    return self.json(400, {"error": "bad after"})
                return self.json(200, panel.events(after))
            if url.path == "/api/report":
                try:
                    issue = int(query.get("issue", [""])[0])
                except ValueError:
                    return self.json(400, {"error": "bad issue"})
                return self.json(*panel.report(issue))
            if url.path == "/api/cover":
                try:
                    issue = int(query.get("issue", [""])[0])
                except ValueError:
                    return self.json(400, {"error": "bad issue"})
                image = panel.cover(issue)
                if image is None:  # 204, not 404: a reel without a video is normal, not an error
                    self.send_response(204)
                    for key, value in HEADERS.items():
                        self.send_header(key, value)
                    self.end_headers()
                    return None
                return self.send(200, image, "image/jpeg")
            if url.path == "/api/log":
                name = query.get("job", [""])[0]
                if name not in JOBS:
                    return self.json(400, {"error": "unknown job"})
                return self.json(200, {"job": name, "log": panel.job_log(name)})
            self.json(404, {"error": "not found"})

        def do_POST(self) -> None:  # noqa: N802
            if not self.allowed(api=True):
                return
            if urlparse(self.path).path != "/api/action":
                return self.json(404, {"error": "not found"})
            try:
                length = int(self.headers.get("Content-Length") or 0)
            except ValueError:
                length = -1
            if not 0 < length <= MAX_BODY:
                return self.json(400, {"error": "bad body"})
            try:
                body = json.loads(self.rfile.read(length))
            except (ValueError, UnicodeDecodeError):
                return self.json(400, {"error": "bad json"})
            if not isinstance(body, dict):
                return self.json(400, {"error": "bad json"})
            try:
                code, data = panel.action(body)
            except Exception as exc:  # noqa: BLE001  the page shows the error instead of a dropped connection
                log.exception("panel: action %s failed", body.get("action"))
                code, data = 500, {"error": f"{type(exc).__name__}: {exc}"[:500]}
            self.json(code, data)

    return Handler


def make_server(panel: Panel) -> ThreadingHTTPServer:
    server = ThreadingHTTPServer(("127.0.0.1", panel.port), make_handler(panel))
    server.daemon_threads = True
    panel.port = server.server_address[1]  # port 0 picks a free one
    return server


def serve(cfg: Config, port: int) -> int:
    panel = Panel(cfg, port)
    try:
        server = make_server(panel)
    except OSError as exc:
        print(f"cannot listen on 127.0.0.1:{port} ({exc.strerror}): choose another port with panel.port in "
              f"config.yaml or lazareel serve --port N", flush=True)
        return 1
    print(f"lazareel panel: http://localhost:{port}/#token={panel.token}", flush=True)
    print("open it in the browser (Windows too); keep this terminal open, Ctrl+C to stop", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0
