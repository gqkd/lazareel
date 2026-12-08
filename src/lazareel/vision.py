"""Visual analysis with Gemini for videos up to the configured duration.

One request per item: every video part (one, or all the elements of a carousel)
is uploaded with the Files API, analysed together, then deleted. The answer is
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
from typing import Any

from .config import Config

log = logging.getLogger(__name__)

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


class VisionError(RuntimeError):
    pass


def parse_ts(value: str | None) -> float | None:
    """'MM:SS' or 'H:MM:SS' (fractions allowed) to seconds."""
    if not value:
        return None
    m = re.fullmatch(r"\s*(?:(\d+):)?(\d{1,3}):(\d{1,2}(?:\.\d+)?)\s*", value)
    if not m:
        return None
    h, mnt, s = m.groups()
    return int(h or 0) * 3600 + int(mnt) * 60 + float(s)


def build_prompt(caption: str, cfg: Config) -> str:
    template = (PROMPTS_DIR / "vision.md").read_text()
    return template.format(
        max_frames=cfg.max_frames,
        language=LANGUAGE_NAMES.get(cfg.report_language, cfg.report_language),
        caption=(caption or "(empty)").replace("</caption>", ""),
    )


def analyze(videos: list[Path], caption: str, cfg: Config) -> tuple[dict[str, Any], dict[str, Any]]:
    """Return (analysis, usage). Uploaded files are always deleted."""
    from google import genai
    from google.genai import errors, types

    key = os.environ.get("GEMINI_API_KEY")
    if not key:
        raise VisionError("GEMINI_API_KEY is not set (.env)")
    client = genai.Client(api_key=key)
    uploaded = []
    try:
        for path in videos:
            uploaded.append(client.files.upload(file=str(path), config={"mime_type": "video/mp4"}))
        deadline = time.monotonic() + 300
        for i, f in enumerate(uploaded):
            while f.state is None or f.state.name == "PROCESSING":
                if time.monotonic() > deadline:
                    raise VisionError("Gemini file processing timed out")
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

        config = types.GenerateContentConfig(
            response_mime_type="application/json",
            response_json_schema=SCHEMA,
            temperature=0.2,
        )
        response = None
        for attempt in range(3):
            try:
                response = client.models.generate_content(model=cfg.gemini_model, contents=parts, config=config)
                break
            except errors.APIError as exc:
                if getattr(exc, "code", None) in (429, 500, 503) and attempt < 2:
                    wait = 30 * (attempt + 1)
                    log.warning("Gemini %s, retrying in %ss", exc.code, wait)
                    time.sleep(wait)
                    continue
                raise VisionError(f"Gemini error: {exc}") from exc
        text = response.text if response else None
        if not text:
            raise VisionError("Gemini returned an empty answer")
        try:
            analysis = json.loads(text)
        except json.JSONDecodeError as exc:
            raise VisionError(f"Gemini answer is not valid JSON: {exc}") from exc
        um = response.usage_metadata
        usage = {
            "model": cfg.gemini_model,
            "prompt_tokens": getattr(um, "prompt_token_count", None),
            "output_tokens": getattr(um, "candidates_token_count", None),
            "thinking_tokens": getattr(um, "thoughts_token_count", None),
            "total_tokens": getattr(um, "total_token_count", None),
        }
        return analysis, usage
    finally:
        for f in uploaded:
            try:
                client.files.delete(name=f.name)
            except Exception as exc:  # noqa: BLE001
                log.warning("could not delete Gemini file %s: %s", f.name, exc)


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
        at = min(at, max(duration - 0.1, 0))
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
