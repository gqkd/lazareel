"""Report with `claude -p`.

One session whose only tools are WebSearch and WebFetch (no shell, no file tools, no MCP servers, no user settings,
hooks, plugins, CLAUDE.md or memory), with a scrubbed environment and an empty working directory under /tmp. The
input is what came from the public post (metadata, caption, transcript, video analysis), all untrusted and passed
inline. Claude Code attaches the account email to every session (no documented way to leave it out), so a
PreToolUse hook (lazareel.guard) blocks any web call that carries it or another private term.

Python checks how the session was set up, counts the web calls that worked (none means the sources would be
unverified: the step fails), strips images and HTML from the model's text (a rendered image is a network request)
and writes report.md.
"""

from __future__ import annotations

import json
import logging
import os
import re
import shutil
import signal
import shlex
import subprocess
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .config import Categories, Config
from .guard import oauth_account, private_terms
from .state import Item
from .texts import t

log = logging.getLogger(__name__)

PROMPTS_DIR = Path(__file__).resolve().parents[2] / "prompts"
LANGUAGE_NAMES = {"it": "Italian", "en": "English"}
RESEARCH_TOOLS = ("WebSearch", "WebFetch")
STRUCTURED_TOOL = "StructuredOutput"
# what claude needs to find its login and run; everything else (API keys, tokens, session variables) stays out
ENV_KEEP = ("HOME", "PATH", "LANG", "LC_ALL", "LC_CTYPE", "TZ", "USER", "LOGNAME", "TMPDIR", "CLAUDE_CONFIG_DIR")
MAX_INPUT_CHARS = 120_000
RESEARCH_CALLS_HINT = 25
# seen for real: "You've hit your 5-hour limit · resets 3:10am (Europe/Rome)" with api_error_status 429
LIMIT_RE = re.compile(r"usage limit|limit reached|hit your [\w -]*limit|out of (?:extra )?usage|rate.?limit", re.I)
# "resets 3:10am (Europe/Rome)" (5-hour limit) or "resets Dec 13, 7am (Europe/Rome)" (weekly limit)
RESET_RE = re.compile(
    r"resets\s+(?:([A-Za-z]{3})[a-z]*\.?\s+(\d{1,2}),?\s+(?:at\s+)?)?(\d{1,2})(?::(\d{2}))?\s*([ap]m)\b(?:\s*\(([^)]+)\))?",
    re.I,
)
MONTHS = ("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec")
AUTH_RE = re.compile(r"not logged in|please run /login|invalid api key|authentication|unauthori[sz]ed|oauth token", re.I)
DEFAULT_LIMIT_WAIT_S = 3600

_MD = {"type": "string", "description": "markdown, no top-level heading, no images, no HTML"}
RESEARCH_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "title": {"type": "string", "description": "short report title, max 80 characters"},
        "verdict": {"type": "string", "description": "one line for the index, max 100 characters"},
        "summary": _MD,
        "verified_sources": _MD,
        "reviews": _MD,
        "alternatives": _MD,
        "judgement": _MD,
        "actions": _MD,
        "test_plan": _MD,
        "sources": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {"title": {"type": "string"}, "url": {"type": "string"}},
                "required": ["title", "url"],
            },
        },
    },
    "required": [
        "title", "verdict", "summary", "verified_sources", "reviews", "alternatives", "judgement", "actions",
        "test_plan", "sources",
    ],
}


def research_schema(categories: Categories) -> dict[str, Any]:
    """RESEARCH_SCHEMA, plus the category (one of the user's, nothing else) when categories are configured."""
    if not categories.enabled:
        return RESEARCH_SCHEMA
    schema = json.loads(json.dumps(RESEARCH_SCHEMA))
    schema["properties"]["category"] = {"type": "string", "enum": list(categories.names)}
    schema["required"].append("category")
    return schema


def categories_text(categories: Categories) -> str:
    """The user's categories for a prompt: one per line with its description."""
    return "\n".join(f'- "{name}"' + (f": {desc}" if desc else "") for name, desc in categories.items)


def category_prompt(categories: Categories) -> str:
    if not categories.enabled:
        return ""
    return (
        "Also return category: the one of the user's categories this video belongs to, by its main topic.\n"
        f"{categories_text(categories)}\n"
        f'If none of them fits clearly, return "{categories.default}".'
    )


class ReportError(RuntimeError):
    """transient=True: worth another attempt. retry_after: the Claude usage limit is reached, wait that long
    without spending attempts."""

    def __init__(self, message: str, transient: bool = False, retry_after: float | None = None):
        super().__init__(message)
        self.transient = transient
        self.retry_after = retry_after


# claude invocation


def clean_env(environ: dict[str, str] | None = None, token_file: Path | None = None) -> dict[str, str]:
    """token_file (LAZAREEL_CLAUDE_TOKEN_FILE): an OAuth token of another Claude account, for example one made with
    `claude setup-token`; the session runs on that account instead of the claude login. Claude Code still attaches
    the email of the stored login (~/.claude.json) to it (seen for real), so the guard keeps reading that one."""
    environ = os.environ if environ is None else environ
    env = {k: environ[k] for k in ENV_KEEP if environ.get(k)}
    if token_file is not None:
        try:
            token = token_file.read_text().strip()
        except OSError:
            token = ""
        if not token:
            raise ReportError(f"the Claude token file cannot be read or is empty: {token_file} (LAZAREEL_CLAUDE_TOKEN_FILE)")
        env["CLAUDE_CODE_OAUTH_TOKEN"] = token
    env.setdefault("LANG", "C.UTF-8")
    env["TERM"] = "dumb"
    env["CLAUDE_CODE_DISABLE_CLAUDE_MDS"] = "1"
    env["CLAUDE_CODE_DISABLE_AUTO_MEMORY"] = "1"
    return env


def guard_settings(hook: Path) -> str:
    """--settings JSON: run the guard before every web call. (--safe-mode would drop this hook; --restricted keeps
    --settings and ignores the user's own settings, hooks and plugins.)"""
    entry = {"matcher": "WebSearch|WebFetch", "hooks": [{"type": "command", "command": shlex.quote(str(hook))}]}
    return json.dumps({"hooks": {"PreToolUse": [entry]}})


def write_guard(work: Path, terms_file: Path, log_file: Path) -> Path:
    """A wrapper in the work dir: the block message shows its path only, and a missing interpreter blocks too."""
    hook = work / "guard.sh"
    py = shlex.quote(sys.executable)
    hook.write_text(
        "#!/bin/sh\n"
        f"{py} -I -m lazareel.guard {shlex.quote(str(terms_file))} {shlex.quote(str(log_file))} || exit 2\n"
    )
    hook.chmod(0o700)
    return hook


def report_model(cfg: Config, label: str) -> str | None:
    """The label's own model (labels.items.<name>.model) if set, else report.model (None: account default)."""
    spec = cfg.labels.get(label)
    return (spec.model if spec else None) or cfg.report_model


def claude_command(
    tools: tuple[str, ...], schema: dict[str, Any], system_prompt: str, cfg: Config, settings: str | None = None,
    model: str | None = None,
) -> list[str]:
    cmd = [
        "claude", "-p",
        "--restricted",  # no code-running tools, no user/project settings, file tools confined to the cwd
        "--strict-mcp-config",
        "--disable-slash-commands",
        "--tools", ",".join(tools),  # "" means none: StructuredOutput stays, it carries the answer
        "--permission-mode", "dontAsk",
        "--permission-prompts", "none",
        "--no-session-persistence",
        "--output-format", "stream-json", "--verbose",
        "--system-prompt", system_prompt,
        "--json-schema", json.dumps(schema),
    ]
    if tools:
        cmd += ["--allowedTools", ",".join(tools)]
    if settings:
        cmd += ["--settings", settings]
    if model:
        cmd += ["--model", model]
    if cfg.report_effort:
        cmd += ["--effort", cfg.report_effort]
    return cmd


@dataclass
class ClaudeRun:
    init: dict[str, Any] = field(default_factory=dict)
    result: dict[str, Any] = field(default_factory=dict)
    calls: list[dict[str, Any]] = field(default_factory=list)  # {"name", "input", "ok", "detail"}
    texts: list[str] = field(default_factory=list)  # tool results of the web tools, to know which URLs were seen
    rate_limit: dict[str, Any] = field(default_factory=dict)  # last rate_limit_event: status, resetsAt, rateLimitType

    @property
    def structured(self) -> dict[str, Any] | None:
        out = self.result.get("structured_output")
        return out if isinstance(out, dict) else None

    @property
    def web_ok(self) -> int:
        return sum(1 for c in self.calls if c["name"] in RESEARCH_TOOLS and c["ok"])

    @property
    def web_failed(self) -> int:
        return sum(1 for c in self.calls if c["name"] in RESEARCH_TOOLS and not c["ok"])

    @property
    def guard_blocked(self) -> int:
        return sum(1 for c in self.calls if c["name"] in RESEARCH_TOOLS and "Blocked by lazareel" in c["detail"])

    @property
    def cost(self) -> float:
        return float(self.result.get("total_cost_usd") or 0)

    def urls_fetched(self) -> set[str]:
        """Pages actually opened with WebFetch."""
        return {
            norm_url(c["input"]["url"]) for c in self.calls
            if c["name"] == "WebFetch" and c["ok"] and isinstance(c["input"].get("url"), str)
        }

    def urls_seen(self) -> set[str]:
        """Pages opened, plus every URL that appeared in a search result or a fetched page."""
        urls = self.urls_fetched()
        for text in self.texts:
            urls.update(norm_url(u) for u in URL_RE.findall(text))
        return urls


URL_RE = re.compile(r"https?://[^\s\"'<>()\[\]{}|\\^`]+")


def norm_url(url: str) -> str:
    url = url.strip().rstrip(".,;:!?)").lower()
    url = re.sub(r"^https?://(www\.)?", "", url)
    return url.split("#")[0].rstrip("/")


def parse_events(lines: list[str]) -> ClaudeRun:
    run = ClaudeRun()
    names: dict[str, tuple[str, dict[str, Any]]] = {}
    for line in lines:
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not isinstance(event, dict):
            continue
        kind = event.get("type")
        if kind == "system" and event.get("subtype") == "init":
            run.init = event
        elif kind == "assistant":
            for block in event.get("message", {}).get("content", []) or []:
                if block.get("type") == "tool_use":
                    names[block.get("id")] = (block.get("name"), block.get("input") or {})
        elif kind == "user":
            content = event.get("message", {}).get("content")
            if not isinstance(content, list):
                continue
            meta = event.get("tool_use_result")
            for block in content:
                if block.get("type") != "tool_result":
                    continue
                name, tool_input = names.get(block.get("tool_use_id"), ("?", {}))
                text = block.get("content")
                text = text if isinstance(text, str) else json.dumps(text, ensure_ascii=False)
                ok = not block.get("is_error")
                code = meta.get("code") if isinstance(meta, dict) else None
                if ok and isinstance(code, int) and not 200 <= code < 400:
                    ok = False  # WebFetch reports an HTTP error as a normal result with its status code
                run.calls.append({"name": name, "input": tool_input, "ok": ok, "detail": text[:300]})
                if ok and name in RESEARCH_TOOLS:
                    run.texts.append(text)
        elif kind == "rate_limit_event" and isinstance(event.get("rate_limit_info"), dict):
            run.rate_limit = event["rate_limit_info"]
        elif kind == "result":
            run.result = event
    return run


def check_session(run: ClaudeRun, tools: tuple[str, ...]) -> None:
    """Refuse a session that is not set up as asked (a Claude Code update could change a default)."""
    init = run.init
    if not init:
        raise ReportError("claude did not report its session setup", transient=True)
    expected = sorted(set(tools) | {STRUCTURED_TOOL})
    if sorted(init.get("tools") or []) != expected:
        raise ReportError(f"claude session has tools {init.get('tools')}, expected {expected}")
    if init.get("mcp_servers"):
        raise ReportError(f"claude session has MCP servers: {init.get('mcp_servers')}")
    if init.get("permissionMode") != "dontAsk":
        raise ReportError(f"claude session permission mode is {init.get('permissionMode')}")
    unexpected = [c["name"] for c in run.calls if c["name"] not in expected]
    if unexpected:
        raise ReportError(f"claude used tools outside the allowed set: {unexpected}")


def seconds_until_reset(text: str, now: float | None = None) -> float | None:
    """Seconds until the reset named in a usage-limit message: "...|<epoch>", "resets 3:10am (Europe/Rome)"
    (the next such time) or "resets Dec 13, 7am (Europe/Rome)"."""
    now = time.time() if now is None else now
    epoch = re.search(r"\|(\d{10})\b", text)
    if epoch:
        return float(epoch.group(1)) - now
    m = RESET_RE.search(text)
    if not m:
        return None
    from datetime import datetime, timedelta
    from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

    month, day, hour, minute, ampm, zone = m.groups()
    hour = int(hour) % 12 + (12 if ampm.lower() == "pm" else 0)
    try:
        tz = ZoneInfo(zone) if zone else None
    except (ZoneInfoNotFoundError, ValueError):
        tz = None
    current = datetime.fromtimestamp(now, tz) if tz else datetime.fromtimestamp(now)
    if month:
        if month.lower() not in MONTHS:
            return None
        try:
            target = current.replace(month=MONTHS.index(month.lower()) + 1, day=int(day), hour=hour,
                                     minute=int(minute or 0), second=0, microsecond=0)
        except ValueError:
            return None
        if target < current - timedelta(days=1):  # "Jan 2" read in late December
            target = target.replace(year=target.year + 1)
        return (target - current).total_seconds()
    target = current.replace(hour=hour, minute=int(minute or 0), second=0, microsecond=0)
    if target <= current:
        target += timedelta(days=1)
    return (target - current).total_seconds()


def classify_failure(result: dict[str, Any], stderr: str, rate_limit: dict[str, Any] | None = None) -> ReportError:
    text = f"{result.get('result') or ''} {stderr}".strip()
    rejected = (rate_limit or {}).get("status") == "rejected"
    if rejected or result.get("api_error_status") == 429 or LIMIT_RE.search(text):
        until = None
        if rejected and isinstance(rate_limit.get("resetsAt"), (int, float)):
            until = float(rate_limit["resetsAt"]) - time.time()  # claude's own reset time, the weekly one too
        if until is None:
            until = seconds_until_reset(text)
        wait = max(until + 60, 300) if until is not None else DEFAULT_LIMIT_WAIT_S
        return ReportError(f"Claude usage limit: {text[:300]}", transient=True, retry_after=wait)
    if AUTH_RE.search(text):
        return ReportError(f"claude is not logged in or its login expired: {text.strip()[:300]}")
    return ReportError(f"claude failed: {text[:500]} {result.get('api_error_status') or ''}".strip(), transient=True)


def run_claude(
    prompt: str, tools: tuple[str, ...], schema: dict[str, Any], system_prompt: str, cfg: Config,
    cwd: Path, timeout: int, log_path: Path, settings: str | None = None, model: str | None = None,
) -> ClaudeRun:
    cmd = claude_command(tools, schema, system_prompt, cfg, settings, model)
    started = time.monotonic()
    proc = subprocess.Popen(
        cmd, cwd=cwd, env=clean_env(token_file=cfg.claude_token_file), stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        text=True, start_new_session=True,  # own process group: a timeout kills claude and its children
    )
    try:
        stdout, stderr = proc.communicate(prompt, timeout=timeout)
    except subprocess.TimeoutExpired:
        os.killpg(proc.pid, signal.SIGKILL)
        stdout, stderr = proc.communicate()
        log_path.write_text(stdout or "")
        raise ReportError(f"claude timed out after {timeout}s", transient=True) from None
    except FileNotFoundError as exc:
        raise ReportError("the claude command is not installed or not in PATH") from exc
    log_path.write_text(stdout or "")
    if stderr:
        log_path.with_suffix(".stderr.txt").write_text(stderr)
    run = parse_events((stdout or "").splitlines())
    seconds = round(time.monotonic() - started, 1)
    log.info(
        "claude %s: exit %s in %ss, %d web call(s) ok, %d failed, cost %s",
        log_path.stem, proc.returncode, seconds, run.web_ok, run.web_failed, run.result.get("total_cost_usd"),
    )
    if run.init:
        check_session(run, tools)
    if not run.result or run.result.get("is_error") or proc.returncode != 0:
        raise classify_failure(run.result, stderr or "", run.rate_limit)
    check_session(run, tools)
    if run.structured is None:
        raise ReportError("claude returned no structured output", transient=True)
    run.result["seconds"] = seconds
    return run


# prompts


def _prompt(name: str) -> str:
    return (PROMPTS_DIR / name).read_text()


def tagged(tag: str, text: str, limit: int = MAX_INPUT_CHARS) -> str:
    """Untrusted text inside a tag it cannot close."""
    text = (text or "").replace(f"</{tag}>", "").strip() or "(empty)"
    if len(text) > limit:
        text = text[:limit] + "\n[truncated]"
    return f"<{tag}>\n{text}\n</{tag}>"


def overlay_text(cfg: Config, label: str) -> str:
    spec = cfg.labels.get(label)
    path = spec.overlay if spec else None
    if not path or not path.exists():
        return ""
    body = path.read_text().strip()
    return f'Guidance for the label "{label}":\n{body}' if body else ""


def public_metadata(dl: dict[str, Any]) -> dict[str, Any]:
    """Only what came from the public post: no issue, vault or local path."""
    keys = ("platform", "canonical_url", "title", "author_handle", "author_name", "upload_date", "duration",
            "links", "hashtags", "mentions", "tags", "is_carousel")
    return {k: dl.get(k) for k in keys if dl.get(k) not in (None, [], "")}


def build_research_prompt(cfg: Config, label: str, dl: dict[str, Any], transcript: str, analysis: str) -> str:
    lang = LANGUAGE_NAMES.get(cfg.report_language, cfg.report_language)
    data = "\n\n".join([
        tagged("metadata", json.dumps(public_metadata(dl), ensure_ascii=False, indent=1)),
        tagged("caption", dl.get("caption") or ""),
        tagged("transcript", transcript),
        tagged("video_analysis", analysis or "(no visual analysis for this video)"),
    ])
    return _prompt("report_research.md").format(
        language=lang, label=label, overlay=overlay_text(cfg, label), max_calls=RESEARCH_CALLS_HINT,
        today=time.strftime("%Y-%m-%d"), data=data, categories=category_prompt(cfg.categories),
    )


def system_prompt(cfg: Config) -> str:
    return _prompt("report_system.md").format(language=LANGUAGE_NAMES.get(cfg.report_language, cfg.report_language))


# rendering

IMAGE_RE = re.compile(r"!\[([^\]]*)\]\s*(?:\([^)]*\)|\[[^\]]*\])")
HTML_RE = re.compile(r"</?[A-Za-z][A-Za-z0-9-]*(?:\s[^<>]*)?/?>")
REF_DEF_RE = re.compile(r"(?m)^\s{0,3}\[[^\]]+\]:\s*\S+.*$")


def no_long_dashes(text: str) -> str:
    text = re.sub(r"(?m)^(\s*)[—–]\s*", r"\1- ", text)  # a dash used as a bullet
    text = re.sub(r"(\d)\s*[–—]\s*(\d)", r"\1-\2", text)  # ranges: 2024-2025, 3-5
    text = re.sub(r"\s*[—–]\s*", ", ", text)
    return text.replace(", ,", ",").replace(",,", ",")


def safe_markdown(text: Any) -> str:
    """Model text for report.md: no images or HTML (GitHub would fetch them when the report is opened), no
    reference-style link definitions, no long dashes."""
    text = str(text or "").strip()
    text = IMAGE_RE.sub(lambda m: m.group(1), text)
    text = HTML_RE.sub("", text)
    text = REF_DEF_RE.sub("", text)
    return no_long_dashes(text).strip()


def one_line(text: Any, limit: int) -> str:
    line = " ".join(safe_markdown(text).split())
    return line if len(line) <= limit else line[: limit - 1].rstrip() + "…"


def category_line(lang: str, category: str) -> str:
    return f"**{t(lang, 'rep_category')}:** {one_line(category, 60)}  "


def set_category_line(md: str, lang: str, category: str) -> str:
    """report.md with its category line set: replaced, or added under the label line (older reports)."""
    line = category_line(lang, category)
    current = re.compile(rf"(?m)^\*\*{re.escape(t(lang, 'rep_category'))}:\*\* .*$")
    if current.search(md):
        return current.sub(lambda _: line, md, count=1)
    label = re.compile(rf"(?m)^\*\*{re.escape(t(lang, 'rep_label'))}:\*\* .*$")
    found = label.search(md)
    return md[: found.end()] + "\n" + line + md[found.end():] if found else md


def render_report(
    research: dict[str, Any], dl: dict[str, Any], label: str, lang: str, seen: set[str], model: str | None,
    fetched: set[str] | None = None, category: str | None = None,
) -> str:
    """seen: URLs that appeared in the research (search results or pages); fetched: pages actually opened.
    A source neither opened nor seen is marked as not found, one only seen in search results as such."""
    def section(key: str, body: str) -> list[str]:
        return [f"## {t(lang, key)}", "", body or "-", ""]

    title = one_line(research.get("title"), 120) or dl.get("title") or dl.get("video_id")
    author = dl.get("author_handle") or dl.get("author_name") or ""
    video = f"[{dl.get('platform')}{' @' + author if author else ''}]({dl.get('canonical_url')})"
    lines = [
        f"# {title}", "",
        f"**{t(lang, 'rep_video')}:** {video}  ",
        f"**{t(lang, 'rep_label')}:** {label}  ",
        *([category_line(lang, category)] if category else []),
        f"**{t(lang, 'rep_verdict')}:** {one_line(research.get('verdict'), 160)}", "",
    ]
    lines += section("rep_summary", safe_markdown(research.get("summary")))
    lines += section("rep_verified_sources", safe_markdown(research.get("verified_sources")))
    lines += section("rep_reviews", safe_markdown(research.get("reviews")))
    lines += section("rep_alternatives", safe_markdown(research.get("alternatives")))
    lines += section("rep_judgement", safe_markdown(research.get("judgement")))
    lines += section("rep_actions", safe_markdown(research.get("actions")))
    lines += section("rep_test_plan", safe_markdown(research.get("test_plan")))
    sources = []
    for src in research.get("sources") or []:
        url = str(src.get("url") or "").strip()
        if not url.startswith(("http://", "https://")) or any(c in url for c in " <>()"):
            continue
        key = norm_url(url)
        if fetched is not None and key in fetched:
            mark = ""
        elif key in seen:
            mark = f" ({t(lang, 'rep_search_only')})" if fetched is not None else ""
        else:
            mark = f" ({t(lang, 'rep_unverified')})"
        sources.append(f"- [{one_line(src.get('title') or url, 150)}]({url}){mark}")
    lines += section("rep_sources", "\n".join(sources))
    lines += ["---", "", t(lang, "rep_footer", model=model or "claude", date=time.strftime("%Y-%m-%d")), ""]
    return "\n".join(lines)


# the step


def generate_report(item: Item, item_dir: Path, dl: dict[str, Any], cfg: Config) -> dict[str, Any]:
    """Write report.md and report.json in item_dir; return the facts for meta.json and INDEX.md."""
    started = time.monotonic()
    lang = cfg.report_language
    read = lambda name: (item_dir / name).read_text() if (item_dir / name).exists() else ""  # noqa: E731
    logs = item_dir / "claude"
    if logs.exists():
        shutil.rmtree(logs)
    logs.mkdir()
    work = cfg.report_work_dir / item.key  # empty cwd outside the vault and the data dir
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    system = system_prompt(cfg)
    terms = private_terms(cfg.report_private_terms)
    if not any("@" in term for term in terms):
        if oauth_account() is not None:  # logged in, but the email is not where it was: the guard would pass it
            raise ReportError("the privacy guard cannot read the account email (~/.claude.json): refusing the research")
        log.warning("no Claude account login found (API key?): the privacy guard checks only the configured terms")
    terms_file = cfg.data_dir / "guard_terms.json"
    terms_file.write_text(json.dumps(terms))
    terms_file.chmod(0o600)
    guard_log = logs / "guard.jsonl"
    settings = guard_settings(write_guard(work, terms_file, guard_log))
    try:
        prompt = build_research_prompt(cfg, item.label, dl, read("transcript.md"), read("analisi_video.md"))
        r1 = run_claude(prompt, RESEARCH_TOOLS, research_schema(cfg.categories), system, cfg, work,
                        cfg.report_timeout_s, logs / "research.jsonl", settings, report_model(cfg, item.label))
        web_calls = sum(1 for c in r1.calls if c["name"] in RESEARCH_TOOLS)
        checks = len(guard_log.read_text().splitlines()) if guard_log.exists() else 0
        if checks < web_calls:
            raise ReportError(f"the privacy guard checked {checks} of {web_calls} web calls: refusing the report")
        if r1.guard_blocked:
            log.warning("issue #%s: the privacy guard blocked %d web call(s)", item.issue, r1.guard_blocked)
        if r1.web_ok == 0:
            raise ReportError(
                f"no web search or fetch succeeded ({r1.web_failed} failed): the sources would be unverified",
                transient=True,
            )
        research = r1.structured or {}
    finally:
        shutil.rmtree(work, ignore_errors=True)

    model = r1.init.get("model")
    cats = cfg.categories
    picked = cats.resolve(research.get("category"))  # Claude's choice, only from the user's list
    kept = item.category_manual and item.category in cats.names  # the user's own choice wins
    (item_dir / "report.md").write_text(render_report(
        research, dl, item.label, lang, r1.urls_seen(), model, r1.urls_fetched(),
        category=item.category if kept else picked,
    ))
    info = {
        "title": one_line(research.get("title"), 120),
        "verdict": one_line(research.get("verdict"), 160),
        "model": model,
        "claude_code_version": r1.init.get("claude_code_version"),
        "web_calls": r1.web_ok,
        "web_failed": r1.web_failed,
        "guard_blocked": r1.guard_blocked,
        "cost_usd": round(r1.cost, 4),
        "category": picked,
        "seconds": round(time.monotonic() - started, 1),
    }
    (item_dir / "report.json").write_text(
        json.dumps({"research": research, "stats": info}, ensure_ascii=False, indent=1)
    )
    return info
