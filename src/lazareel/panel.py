"""Local control panel: `lazareel serve`, a page on http://127.0.0.1:<port>.

It shows the queue, the recent events (as browser notifications with a sound), the pauses and the schedule, and
it can start a collect or a whisper pass, retry an issue, pause the automatic runs and edit the schedule.

Safety: the server listens on 127.0.0.1 only and answers only when the Host header is localhost or 127.0.0.1 with
its port (against DNS rebinding). Every API call needs the token (a header, so other sites cannot forge it), and
actions are POST requests. Jobs run as `lazareel` subprocesses, so the usual locks apply. Text that comes from
outside (titles, errors, events) is sent as JSON and the page renders it as text, never as HTML.
"""

from __future__ import annotations

import hmac
import json
import logging
import secrets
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
)
from .publish import Vault
from .state import State

log = logging.getLogger(__name__)

STATIC = Path(__file__).resolve().parent / "panel_static"
MAX_BODY = 16_384
JOB_ARGS = {
    "collect": ["run", "--ignore-pause"],
    "transcribe": ["transcribe", "--ignore-pause"],
}
HEADERS = {
    "Content-Security-Policy": (
        "default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; img-src 'self'; "
        "base-uri 'none'; form-action 'none'; frame-ancestors 'none'"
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

    def status(self) -> dict[str, Any]:
        code = self.proc.poll()
        return {"name": self.name, "running": code is None, "exit_code": code, "started": self.started}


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

    # data

    def state(self) -> State:
        return State(self.cfg.db_path)  # one connection per request: sqlite objects stay in their thread

    def snapshot(self) -> dict[str, Any]:
        state = self.state()
        try:
            items = []
            for item in sorted(state.items(), key=lambda i: i.issue, reverse=True):
                steps = state.steps_for(item.issue)
                report = steps.get("report")
                info = (report.data or {}).get("report", {}) if report else {}
                errors = [f"{n}: {s.last_error}" for n, s in steps.items() if s.last_error and s.status == "failed"]
                items.append({
                    "issue": item.issue,
                    "issue_url": item.issue_url if str(item.issue_url or "").startswith("https://github.com/") else None,
                    "label": item.label,
                    "platform": item.platform,
                    "video_id": item.video_id,
                    "status": item.status,
                    "steps": {
                        name: {"status": steps[name].status, "attempts": steps[name].attempts} if name in steps else None
                        for name in STEPS
                    },
                    "title": info.get("title"),
                    "verdict": info.get("verdict"),
                    "report_url": self.vault.report_url(item.folder) if item.folder else None,
                    "error": errors[0][:300] if errors else None,
                })
            whisper = sum(
                1 for i in items
                if i["status"] == "active" and (i["steps"].get("transcribe") or {}).get("status") == "waiting"
            )
            schedule, source = cron.effective_schedule(self.cfg, state)
            version, age = ytdlp_version()
            last = state.recent_events(limit=1)
            with self.lock:
                jobs = {name: job.status() for name, job in self.jobs.items()}
            return {
                "lang": self.cfg.report_language,
                "items": items,
                "whisper_queue": whisper,
                "paused": state.get_setting(PAUSE_KEY) == "1",
                "gemini_models": [
                    {"model": m, "paused_until": gemini_pauses(state).get(m)} for m in self.cfg.gemini_models
                ],
                "claude_paused_until": claude_paused_until(state) or None,
                "schedule": schedule,
                "schedule_source": source,
                "ytdlp": {"version": version, "age_days": age},
                "jobs": jobs,
                "last_event_id": last[0]["id"] if last else 0,
                "now": time.time(),
            }
        finally:
            state.close()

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

    def start(self, name: str) -> tuple[int, dict[str, Any]]:
        with self.lock:
            job = self.jobs.get(name)
            if job and job.proc.poll() is None:
                return 409, {"error": f"{name} is already running"}
            log_path = self.cfg.logs_dir / f"panel-{name}.log"
            proc = self.launcher(self.cfg, name, JOB_ARGS[name], log_path)
            self.jobs[name] = Job(name, proc, log_path, time.time())
        log.info("panel: started %s (pid %s)", name, proc.pid)
        return 202, {"started": name}

    def action(self, body: dict[str, Any]) -> tuple[int, dict[str, Any]]:
        action = body.get("action")
        if action in JOB_ARGS:
            return self.start(action)
        state = self.state()
        try:
            if action == "retry":
                issue = body.get("issue")
                if not isinstance(issue, int) or not state.get_item(issue):
                    return 400, {"error": "unknown issue"}
                Pipeline(self.cfg, state, self.github(self.cfg.vault_repo)).retry(issue)
                return 200, {"retried": issue}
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
            if url.path == "/api/log":
                name = query.get("job", [""])[0]
                if name not in JOB_ARGS:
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
            code, data = panel.action(body)
            self.json(code, data)

    return Handler


def make_server(panel: Panel) -> ThreadingHTTPServer:
    server = ThreadingHTTPServer(("127.0.0.1", panel.port), make_handler(panel))
    server.daemon_threads = True
    panel.port = server.server_address[1]  # port 0 picks a free one
    return server


def serve(cfg: Config, port: int) -> int:
    panel = Panel(cfg, port)
    server = make_server(panel)
    print(f"lazareel panel: http://localhost:{port}/#token={panel.token}", flush=True)
    print("open it in the browser (Windows too); keep this terminal open, Ctrl+C to stop", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0
