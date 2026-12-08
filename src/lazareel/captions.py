"""Parse subtitle files (YouTube json3, WebVTT, SRT) into timed segments."""

from __future__ import annotations

import html
import json
import re
from dataclasses import dataclass
from pathlib import Path


@dataclass
class Segment:
    start: float
    end: float
    text: str


def parse_json3(data: dict) -> list[Segment]:
    segments: list[Segment] = []
    for event in data.get("events", []):
        segs = event.get("segs")
        if not segs:
            continue
        text = "".join(s.get("utf8", "") for s in segs).replace("\n", " ").strip()
        if not text:
            continue
        start = event.get("tStartMs", 0) / 1000
        end = start + event.get("dDurationMs", 0) / 1000
        segments.append(Segment(start, end, " ".join(text.split())))
    _clamp(segments)
    return segments


TIME_RE = re.compile(r"(?:(\d+):)?(\d{1,2}):(\d{2})[.,](\d{3})")
CUE_RE = re.compile(rf"({TIME_RE.pattern})\s*-->\s*({TIME_RE.pattern})")
TAG_RE = re.compile(r"<[^>]+>")


def _seconds(ts: str) -> float:
    m = TIME_RE.fullmatch(ts.strip())
    if not m:
        raise ValueError(f"bad timestamp: {ts}")
    h, mnt, s, ms = m.groups()
    return int(h or 0) * 3600 + int(mnt) * 60 + int(s) + int(ms) / 1000


def parse_cues(text: str) -> list[Segment]:
    """WebVTT or SRT. Rolling captions (each cue repeating the previous line) are deduplicated."""
    segments: list[Segment] = []
    recent: list[str] = []
    lines = text.replace("\r\n", "\n").split("\n")
    i = 0
    while i < len(lines):
        m = CUE_RE.search(lines[i])
        if not m:
            i += 1
            continue
        start = _seconds(m.group(1))
        end = _seconds(m.group(6))
        i += 1
        while i < len(lines) and lines[i].strip():
            line = " ".join(html.unescape(TAG_RE.sub("", lines[i])).split())
            i += 1
            if not line or line in recent:
                continue
            segments.append(Segment(start, end, line))
            recent = (recent + [line])[-3:]
    _clamp(segments)
    return segments


def parse_mmss(value: str | None) -> float | None:
    """'MM:SS' or 'H:MM:SS' (fractions allowed) to seconds; None if unparsable."""
    if not value:
        return None
    m = re.fullmatch(r"\s*(?:(\d+):)?(\d{1,3}):(\d{1,2}(?:\.\d+)?)\s*", value)
    if not m:
        return None
    h, mnt, s = m.groups()
    return int(h or 0) * 3600 + int(mnt) * 60 + float(s)


def parse_file(path: Path) -> list[Segment]:
    if path.suffix == ".json3":
        return parse_json3(json.loads(path.read_text()))
    return parse_cues(path.read_text(errors="replace"))


def _clamp(segments: list[Segment]) -> None:
    for a, b in zip(segments, segments[1:]):
        if a.end > b.start:
            a.end = max(a.start, b.start)
