"""Visual analysis with Gemini for videos up to the configured duration.

One request per item: every video part (one, or all the elements of a carousel)
is uploaded with the Files API, analysed together, then deleted. The models of
vision.gemini_models are tried in order on the same upload when one is out of
quota or overloaded. The answer is
JSON (schema below) with the transcript, an on-screen timeline, the entities
shown or mentioned and the timestamps of the key frames.
"""

from __future__ import annotations

import json
import logging
import os
import re
import subprocess
import time
from pathlib import Path
from typing import Any, Callable, Sequence, TypeVar

from .captions import parse_mmss as parse_ts
from .config import Config
from .publish import cell
from .texts import t

log = logging.getLogger(__name__)
T = TypeVar("T")

PROMPTS_DIR = Path(__file__).resolve().parents[2] / "prompts"
LANGUAGE_NAMES = {"it": "Italian", "en": "English"}

_TS = {"type": "string", "description": "MM:SS"}
SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "summary": {"type": "string"},
        "spoken_language": {"type": "string", "description": "ISO 639-1 code of the speech, empty if none"},
        "transcript": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {"part": {"type": "integer"}, "start": _TS, "end": _TS, "text": {"type": "string"}},
                "required": ["part", "start", "end", "text"],
            },
        },
        "on_screen": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "part": {"type": "integer"},
                    "start": _TS,
                    "end": _TS,
                    "visual": {"type": "string"},
                    "text_on_screen": {"type": "string"},
                    "speech": {"type": "string"},
                },
                "required": ["part", "start", "visual"],
            },
        },
        "entities": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "kind": {
                        "type": "string",
                        "enum": ["repo", "url", "tool", "product", "library", "company", "command", "person", "other"],
                    },
                    "name": {"type": "string"},
                    "url": {"type": "string"},
                    "part": {"type": "integer"},
                    "at": _TS,
                    "source": {"type": "string", "enum": ["screen", "speech", "both", "caption"]},
                },
                "required": ["kind", "name", "source"],
            },
        },
        "key_frames": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {"part": {"type": "integer"}, "at": _TS, "reason": {"type": "string"}},
                "required": ["part", "at", "reason"],
            },
        },
    },
    "required": ["summary", "spoken_language", "transcript", "on_screen", "entities", "key_frames"],
}


UPLOAD_PREFIX = "lazareel-"
FRAME_DELAY_S = 1.0


REQUEST_TIMEOUT_MS = 600_000  # a hung request must not stall the collect lock
TRANSIENT_CODES = (408, 429, 500, 502, 503, 504)


class VisionError(RuntimeError):
    """transient=True: worth retrying later, and the item may fall back to whisper.
    retry_after: seconds until a quota resets; the item waits instead of spending attempts.
    next_model=True: the failure belongs to the model (quota, overload, unusable answer, unknown model), so
    the next model of vision.gemini_models is worth a try with the same upload. Network errors, timeouts,
    a bad key or a rejected file end the pass instead: another model would not fix them."""

    def __init__(
        self, message: str, transient: bool = False, retry_after: float | None = None, next_model: bool = False
    ):
        super().__init__(message)
        self.transient = transient
        self.retry_after = retry_after
        self.next_model = next_model


def retry_after_seconds(details: Any) -> float | None:
    """RetryInfo.retryDelay (e.g. '48083s') from a Gemini error body."""
    match = re.search(r"'retryDelay': '(\d+(?:\.\d+)?)s'", str(details))
    return float(match.group(1)) if match else None


def _delete(client: Any, name: str) -> bool:
    for attempt in range(3):
        try:
            client.files.delete(name=name)
            return True
        except Exception as exc:  # noqa: BLE001  network hiccups: retry, files expire after 48h anyway
            if attempt == 2:
                log.warning("could not delete Gemini file %s: %s", name, exc)
            time.sleep(2 * (attempt + 1))
    return False


def cleanup_leftovers(client: Any) -> int:
    """Delete files a previous run uploaded but could not delete (only ours, by display name)."""
    removed = 0
    try:
        for f in client.files.list():
            if (f.display_name or "").startswith(UPLOAD_PREFIX) and _delete(client, f.name):
                removed += 1
    except Exception as exc:  # noqa: BLE001
        log.warning("could not list Gemini files: %s", exc)
    if removed:
        log.info("deleted %d leftover Gemini file(s)", removed)
    return removed


def build_prompt(caption: str, cfg: Config) -> str:
    template = (PROMPTS_DIR / "vision.md").read_text()
    return template.format(
        max_frames=cfg.max_frames,
        language=LANGUAGE_NAMES.get(cfg.report_language, cfg.report_language),
        caption=(caption or "(empty)").replace("</caption>", ""),
    )


def run_chain(
    models: Sequence[str],
    attempt: Callable[[str, bool], T],
    on_quota: Callable[[str, float], None] | None = None,
) -> tuple[T, list[tuple[str, str]]]:
    """Try the models in order with attempt(model, last). A failure that belongs to the model moves on to the
    next one; a quota hit is reported through on_quota even when a later model answers. Returns the first
    answer and the (model, error) pairs skipped before it."""
    skipped: list[tuple[str, str]] = []
    failures: list[VisionError] = []
    for i, model in enumerate(models):
        last = i == len(models) - 1
        try:
            return attempt(model, last), skipped
        except VisionError as exc:
            if not exc.next_model:
                raise
            if exc.retry_after and on_quota:
                on_quota(model, exc.retry_after)
            log.warning("Gemini %s failed: %s%s", model, exc, "" if last else "; trying the next model")
            skipped.append((model, str(exc)[:300]))
            failures.append(exc)
    if not failures:
        raise VisionError("no Gemini model to try (vision.gemini_models)")
    summary = " | ".join(str(e)[:300] for e in failures)
    if all(e.retry_after for e in failures):
        wait = min(e.retry_after or 0 for e in failures)
        raise VisionError(f"quota exhausted on every model: {summary}", transient=True, retry_after=wait)
    raise VisionError(summary, transient=any(e.transient for e in failures))


def _generate(client: Any, model: str, parts: list[Any], retry: bool) -> tuple[dict[str, Any], dict[str, Any]]:
    """One model, one request (two with retry=True: the last model of the chain waits and tries again once)."""
    from google.genai import errors, types

    config = types.GenerateContentConfig(
        response_mime_type="application/json",
        response_json_schema=SCHEMA,
        temperature=0.2,
    )
    response = None
    for attempt in range(2 if retry else 1):  # every request, failed ones included, counts toward the daily quota
        try:
            response = client.models.generate_content(model=model, contents=parts, config=config)
            break
        except errors.APIError as exc:
            code = getattr(exc, "code", None)
            wait_quota = retry_after_seconds(getattr(exc, "details", None)) if code == 429 else None
            if wait_quota and wait_quota > 120:
                raise VisionError(
                    f"{model}: quota exhausted, it resets in {wait_quota / 3600:.1f}h", transient=True,
                    retry_after=wait_quota, next_model=True,
                ) from exc
            transient = code in TRANSIENT_CODES
            if transient and retry and attempt == 0:
                wait = int(wait_quota or 60)
                log.warning("Gemini %s: %s, retrying in %ss", model, code, wait)
                time.sleep(wait)
                continue
            # 404: the model is unknown or retired, the next one may still work
            raise VisionError(f"{model}: {exc}", transient=transient, next_model=transient or code == 404) from exc
    text = response.text if response else None
    if not text:
        raise VisionError(f"{model} returned an empty answer", transient=True, next_model=True)
    try:
        analysis = json.loads(text)
    except json.JSONDecodeError as exc:
        raise VisionError(f"{model} answer is not valid JSON: {exc}", transient=True, next_model=True) from exc
    um = response.usage_metadata
    usage = {
        "model": model,
        "prompt_tokens": getattr(um, "prompt_token_count", None),
        "output_tokens": getattr(um, "candidates_token_count", None),
        "thinking_tokens": getattr(um, "thoughts_token_count", None),
        "total_tokens": getattr(um, "total_token_count", None),
    }
    return analysis, usage


def analyze(
    videos: list[Path],
    caption: str,
    cfg: Config,
    models: Sequence[str] | None = None,
    on_quota: Callable[[str, float], None] | None = None,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Return (analysis, usage). The videos are uploaded once and offered to the models in order (default
    cfg.gemini_models); usage["model"] is the one that answered. Uploaded files are always deleted."""
    from google import genai
    from google.genai import errors, types

    key = os.environ.get("GEMINI_API_KEY")
    if not key:
        raise VisionError("GEMINI_API_KEY is not set (.env)")
    models = list(models or cfg.gemini_models)
    http = types.HttpOptions(timeout=REQUEST_TIMEOUT_MS, retry_options=types.HttpRetryOptions(attempts=1))
    client = genai.Client(api_key=key, http_options=http)  # retries are ours: each one costs daily quota
    cleanup_leftovers(client)
    uploaded = []
    try:
        for path in videos:
            config = {"mime_type": "video/mp4", "display_name": f"{UPLOAD_PREFIX}{path.stem}"}
            uploaded.append(client.files.upload(file=str(path), config=config))
        deadline = time.monotonic() + 300
        for i, f in enumerate(uploaded):
            while f.state is None or f.state.name == "PROCESSING":
                if time.monotonic() > deadline:
                    raise VisionError("Gemini file processing timed out", transient=True)
                time.sleep(3)
                f = client.files.get(name=f.name)
            if f.state.name != "ACTIVE":
                raise VisionError(f"Gemini file {f.name} in state {f.state.name}")
            uploaded[i] = f

        parts: list[Any] = []
        for i, f in enumerate(uploaded, 1):
            if len(uploaded) > 1:
                parts.append(f"Part {i}:")
            parts.append(types.Part.from_uri(file_uri=f.uri, mime_type=f.mime_type))
        parts.append(build_prompt(caption, cfg))

        (analysis, usage), skipped = run_chain(
            models, lambda model, last: _generate(client, model, parts, retry=last), on_quota
        )
        if skipped:
            usage["skipped_models"] = [{"model": m, "error": e} for m, e in skipped]
        return analysis, usage
    except VisionError:
        raise
    except errors.APIError as exc:
        raise VisionError(f"Gemini error: {exc}", transient=getattr(exc, "code", None) in TRANSIENT_CODES) from exc
    except (OSError, TimeoutError) as exc:  # network: connection reset, SSL EOF, timeouts
        raise VisionError(f"network error talking to Gemini: {exc}", transient=True) from exc
    except Exception as exc:  # noqa: BLE001  httpx errors are not OSError subclasses
        name = type(exc).__name__
        transient = any(k in name for k in ("Timeout", "Connect", "Network", "Protocol", "RemoteProtocol"))
        raise VisionError(f"{name}: {exc}", transient=transient) from exc
    finally:
        for f in uploaded:
            _delete(client, f.name)


def extract_frames(
    item_dir: Path, media: list[dict[str, Any]], key_frames: list[dict[str, Any]], max_frames: int
) -> list[dict[str, Any]]:
    """Grab the key frames with ffmpeg as small JPEGs in item_dir/frames."""
    out_dir = item_dir / "frames"
    out_dir.mkdir(exist_ok=True)
    for old in out_dir.glob("*.jpg"):
        old.unlink()
    frames: list[dict[str, Any]] = []
    seen: set[tuple[int, int]] = set()
    for kf in key_frames:
        if len(frames) >= max_frames:
            break
        part = int(kf.get("part") or 1)
        at = parse_ts(kf.get("at"))
        if at is None or not 1 <= part <= len(media):
            continue
        m = media[part - 1]
        duration = m.get("duration") or 0
        # Gemini's timestamps are whole seconds and run up to ~1s early: content named at 00:08 may appear
        # at 8.5-9.0s. One second later lands inside anything that stays on screen for a couple of seconds.
        at = min(at + FRAME_DELAY_S, max(duration - 0.1, 0))
        if (part, int(at)) in seen:
            continue
        seen.add((part, int(at)))
        name = f"p{part}_{int(at // 60):02d}m{int(at % 60):02d}s.jpg" if len(media) > 1 else f"{int(at // 60):02d}m{int(at % 60):02d}s.jpg"
        proc = subprocess.run(
            [
                "ffmpeg", "-v", "error", "-y", "-ss", f"{at:.2f}", "-i", str(item_dir / m["file"]),
                "-frames:v", "1", "-vf", "scale='min(720,iw)':-2", "-q:v", "5", str(out_dir / name),
            ],
            capture_output=True, text=True, timeout=60,
        )
        if proc.returncode == 0 and (out_dir / name).exists():
            frames.append({"file": f"frames/{name}", "part": part, "at": kf.get("at"), "reason": kf.get("reason", "")})
        else:
            log.warning("frame at %s (part %s) failed: %s", kf.get("at"), part, proc.stderr.strip()[:200])
    return frames


def _fence(text: str) -> str:
    """Untrusted on-screen text as a literal block that cannot break out of its fence."""
    body = (text or "").strip().replace("~~~", "~ ~ ~")
    return f"~~~text\n{body}\n~~~"


def _where(part: Any, at: Any, parts: int) -> str:
    at = at or ""
    return f"{t_part(part)} {at}".strip() if parts > 1 else str(at)


def t_part(part: Any) -> str:
    return f"[{part}]" if part else ""


def render_markdown(data: dict[str, Any], parts: int, lang: str) -> str:
    """analisi_video.md from analysis.json (analysis, usage, frames)."""
    a = data["analysis"]
    usage = data.get("usage") or {}
    out = [f"# {t(lang, 'vision_title')}", "", t(lang, "vision_note", model=usage.get("model", "Gemini")), ""]
    out += [f"## {t(lang, 'vision_summary')}", "", " ".join((a.get("summary") or "").split()), ""]

    if data.get("frames"):
        out += [f"## {t(lang, 'vision_frames')}", ""]
        for n, f in enumerate(data["frames"], 1):
            where = _where(f.get("part"), f.get("at"), parts)
            out += [f"**{where}** {cell(f.get('reason'), 300)}", "", f"![frame {n}]({f['file']})", ""]

    if a.get("on_screen"):
        out += [f"## {t(lang, 'vision_timeline')}", ""]
        for e in a["on_screen"]:
            span = e.get("start", "") + (f"-{e['end']}" if e.get("end") else "")
            out += [f"### {_where(e.get('part'), span, parts)}", "", cell(e.get("visual"), 600), ""]
            if (e.get("text_on_screen") or "").strip():
                out += [f"{t(lang, 'vision_text_on_screen')}:", "", _fence(e["text_on_screen"]), ""]
            if (e.get("speech") or "").strip():
                out += [f"{t(lang, 'vision_speech')}: {cell(e['speech'], 600)}", ""]

    if a.get("entities"):
        out += [f"## {t(lang, 'vision_entities')}", "", t(lang, "vision_entities_columns"), "|---|---|---|---|---|"]
        for e in a["entities"]:
            url = cell(e.get("url"), 200)
            out.append(
                f"| {cell(e.get('kind'))} | {cell(e.get('name'))} | {url} | "
                f"{cell(_where(e.get('part'), e.get('at'), parts))} | {cell(e.get('source'))} |"
            )
        out.append("")
    return "\n".join(out)
