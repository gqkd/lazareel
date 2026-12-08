"""Transcripts: from subtitle files (light) or faster-whisper (heavy, CPU).

Outputs in the item dir:
  transcript.json  {"source", "language", "sections": [{"title", "segments": [...]}]}
  transcript.md    paragraphs with [mm:ss] timestamps
  transcript.srt
For a carousel, timestamps are global: each element starts where the previous ended.
"""

from __future__ import annotations

import json
import logging
import re
from dataclasses import asdict
from pathlib import Path
from typing import Any

from .captions import Segment, parse_file, parse_mmss
from .texts import t

log = logging.getLogger(__name__)

PARAGRAPH_SECONDS = 30.0
SENTENCE_END = re.compile(r"[.!?…]['\")\]]?$")


def fmt_ts(seconds: float) -> str:
    seconds = int(seconds)
    h, rem = divmod(seconds, 3600)
    m, s = divmod(rem, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m:02d}:{s:02d}"


def _srt_ts(seconds: float) -> str:
    ms = int(round(seconds * 1000))
    h, rem = divmod(ms, 3_600_000)
    m, rem = divmod(rem, 60_000)
    s, ms = divmod(rem, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def paragraphs(segments: list[Segment]) -> list[tuple[float, str]]:
    out: list[tuple[float, str]] = []
    start, buf = None, []
    for seg in segments:
        if start is None:
            start = seg.start
        buf.append(seg.text)
        long_enough = seg.end - start >= PARAGRAPH_SECONDS
        if (long_enough and SENTENCE_END.search(seg.text)) or seg.end - start >= 2 * PARAGRAPH_SECONDS:
            out.append((start, " ".join(buf)))
            start, buf = None, []
    if buf:
        out.append((start or 0.0, " ".join(buf)))
    return out


def write_outputs(
    item_dir: Path, sections: list[dict[str, Any]], source: str, language: str | None, lang: str = "it"
) -> None:
    data = {
        "source": source,
        "language": language,
        "sections": [{"title": s["title"], "segments": [asdict(x) for x in s["segments"]]} for s in sections],
    }
    (item_dir / "transcript.json").write_text(json.dumps(data, ensure_ascii=False, indent=1))

    header = t(lang, "transcript_source", source=t(lang, f"src_{source}"), language=language or t(lang, "na"))
    md = [f"# {t(lang, 'transcript_title')}", "", header, ""]
    srt: list[str] = []
    n = 0
    if not sections:
        md += [t(lang, "no_speech"), ""]
    for section in sections:
        if section["title"]:
            md += [f"## {section['title']}", ""]
        if not section["segments"]:
            md += [t(lang, "no_speech"), ""]
            continue
        for start, text in paragraphs(section["segments"]):
            md += [f"**[{fmt_ts(start)}]** {text}", ""]
        for seg in section["segments"]:
            n += 1
            srt += [str(n), f"{_srt_ts(seg.start)} --> {_srt_ts(seg.end)}", seg.text, ""]
    (item_dir / "transcript.md").write_text("\n".join(md))
    (item_dir / "transcript.srt").write_text("\n".join(srt))


def _sections_for(dl: dict[str, Any], lang: str) -> list[dict[str, Any]]:
    """One section per media element, with its global time offset."""
    offset = 0.0
    sections = []
    for m in dl["media"]:
        title = t(lang, "element", n=m["index"] + 1) if dl["is_carousel"] else None
        sections.append({"title": title, "offset": offset, "media": m, "segments": []})
        offset += m["duration"] or 0.0
    return sections


def from_subtitles(item_dir: Path, dl: dict[str, Any], lang: str) -> bool:
    """Write transcript from the downloaded subtitle track. False if there is none."""
    sub = dl.get("subtitles")
    if not sub:
        return False
    segments = parse_file(item_dir / sub["file"])
    source = "subtitles_manual" if sub["kind"] == "manual" else "subtitles_auto"
    write_outputs(item_dir, [{"title": None, "segments": segments}], source, sub["lang"].removesuffix("-orig"), lang)
    return True


def from_gemini(item_dir: Path, dl: dict[str, Any], analysis: dict[str, Any], lang: str) -> bool:
    """Write the transcript Gemini produced with the visual analysis. An empty list means no speech."""
    segments = analysis.get("transcript")
    if segments is None:
        return False
    sections = _sections_for(dl, lang)
    for seg in segments:
        part = int(seg.get("part") or 1)
        start = parse_mmss(seg.get("start"))
        text = " ".join((seg.get("text") or "").split())
        if start is None or not text or not 1 <= part <= len(sections):
            continue
        end = parse_mmss(seg.get("end"))
        off = sections[part - 1]["offset"]
        sections[part - 1]["segments"].append(Segment(start + off, (end if end and end >= start else start) + off, text))
    for section in sections:
        section["segments"].sort(key=lambda s: s.start)
    out = [{"title": s["title"], "segments": s["segments"]} for s in sections]
    write_outputs(item_dir, out, "gemini", analysis.get("spoken_language") or None, lang)
    return True


def needs_audio_transcript(dl: dict[str, Any]) -> bool:
    return any(m["has_audio"] for m in dl["media"])


def write_no_audio(item_dir: Path, dl: dict[str, Any], lang: str) -> None:
    sections = [{"title": s["title"], "segments": []} for s in _sections_for(dl, lang)]
    write_outputs(item_dir, sections, "none", None, lang)


def whisper_prompt(dl: dict[str, Any], max_chars: int = 400) -> str:
    """Vocabulary hint: caption head plus hashtags, so names like 'Claude Code' come out right."""
    caption = " ".join((dl.get("caption") or "").split())
    caption = re.sub(r"#\w+", "", caption).strip()
    tags = ", ".join(dl.get("hashtags") or [])
    title = dl.get("title") or ""
    text = ". ".join(p for p in (title, caption, tags) if p)
    return text[:max_chars]


class Whisper:
    """Loads the model once per batch."""

    def __init__(self, model: str, compute_type: str, threads: int):
        from faster_whisper import WhisperModel

        self.model = WhisperModel(model, device="cpu", compute_type=compute_type, cpu_threads=threads)

    def transcribe_item(self, item_dir: Path, dl: dict[str, Any], lang: str) -> None:
        prompt = whisper_prompt(dl) or None
        language = None
        sections = _sections_for(dl, lang)
        for section in sections:
            m = section["media"]
            if not m["has_audio"]:
                continue
            segs, info = self.model.transcribe(str(item_dir / m["file"]), vad_filter=True, initial_prompt=prompt)
            off = section["offset"]
            section["segments"] = [Segment(s.start + off, s.end + off, s.text.strip()) for s in segs if s.text.strip()]
            language = language or info.language
        out = [{"title": s["title"], "segments": s["segments"]} for s in sections]
        write_outputs(item_dir, out, "whisper", language, lang)
