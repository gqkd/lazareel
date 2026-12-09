"""Download a video (or every video of an Instagram carousel) with yt-dlp.

Two passes on one YoutubeDL instance: extract metadata, pick at most one subtitle
track (manual first, else the automatic track in the original language), then
download. Everything the platform returns is untrusted data.
"""

from __future__ import annotations

import json
import logging
import re
from pathlib import Path
from typing import Any

import yt_dlp

from .config import Config
from .media import probe
from .urls import VideoRef

log = logging.getLogger(__name__)

LINK_RE = re.compile(r"https?://[^\s<>\"')\]]+")
HASHTAG_RE = re.compile(r"(?<!\w)#(\w+)", re.UNICODE)
MENTION_RE = re.compile(r"(?<![\w.])@([\w.]+)")


class DownloadError(RuntimeError):
    pass


class _Logger:
    def __init__(self) -> None:
        self.warnings: list[str] = []

    def debug(self, msg: str) -> None:
        pass

    def info(self, msg: str) -> None:
        pass

    def warning(self, msg: str) -> None:
        self.warnings.append(msg)

    def error(self, msg: str) -> None:
        log.debug("yt-dlp: %s", msg)


def choose_subtitles(info: dict[str, Any]) -> tuple[str, str] | None:
    """Return ("manual"|"auto", key) or None.

    Manual: the track matching the video language, else the only track.
    Auto: '<lang>-orig', else '<lang>', only when the language is known.
    Unknown language and no unambiguous manual track: None (whisper decides).
    """
    manual = [k for k in (info.get("subtitles") or {}) if k != "live_chat"]
    auto = info.get("automatic_captions") or {}
    lang = (info.get("language") or "").lower()
    base = lang.split("-")[0]

    if manual:
        if base:
            for key in manual:
                k = key.lower()
                if k == lang or k.split("-")[0] == base:
                    return ("manual", key)
        if len(manual) == 1:
            return ("manual", manual[0])
    if base:
        for key in (f"{base}-orig", base, lang):
            if key in auto:
                return ("auto", key)
    return None


def _handle(info: dict[str, Any], platform: str) -> tuple[str, str]:
    """(handle, display name). Instagram: handle in 'channel'. YouTube: '@handle' in uploader_id."""
    if platform == "instagram":
        handle = info.get("channel") or info.get("uploader_id") or ""
    else:
        handle = (info.get("uploader_id") or info.get("channel_id") or "").lstrip("@")
    return handle, info.get("uploader") or info.get("channel") or handle


def download(ref: VideoRef, item_dir: Path, cfg: Config) -> dict[str, Any]:
    media_dir = item_dir / "media"
    media_dir.mkdir(parents=True, exist_ok=True)
    ylog = _Logger()
    opts: dict[str, Any] = {
        "logger": ylog,
        "quiet": True,
        "noprogress": True,
        "format": "bv*+ba/b",
        "format_sort": [f"res:{cfg.max_short_side}"],
        "merge_output_format": "mp4",
        "paths": {"home": str(media_dir)},
        "outtmpl": {"default": "%(id)s.%(ext)s"},
        "subtitlesformat": "json3/vtt/srt/best",
        "retries": 3,
        "sleep_interval_requests": 1,
    }
    if cfg.cookies_file:
        opts["cookiefile"] = str(cfg.cookies_file)

    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(ref.canonical_url, download=False)
            choice = choose_subtitles(info) if info.get("_type") != "playlist" else None
            ydl.params["writesubtitles"] = bool(choice and choice[0] == "manual")
            ydl.params["writeautomaticsub"] = bool(choice and choice[0] == "auto")
            ydl.params["subtitleslangs"] = [choice[1]] if choice else []
            info = ydl.sanitize_info(ydl.process_ie_result(info, download=True))
    except yt_dlp.utils.DownloadError as exc:
        raise DownloadError(str(exc)) from exc

    (item_dir / "info.json").write_text(json.dumps(info, ensure_ascii=False))

    is_carousel = info.get("_type") == "playlist"
    entries = list(info.get("entries") or []) if is_carousel else [info]
    if not entries:
        raise DownloadError("no video found in this post")
    first = entries[0]

    media = []
    for idx, entry in enumerate(entries):
        downloads = entry.get("requested_downloads") or []
        path = Path(downloads[0]["filepath"]) if downloads and downloads[0].get("filepath") else None
        if not path or not path.exists():
            raise DownloadError(f"media file missing for entry {idx + 1}")
        mi = probe(path)
        media.append({"index": idx, "id": entry.get("id"), "file": str(path.relative_to(item_dir)), **mi.to_dict()})

    subtitles = None
    if choice:
        req = (info.get("requested_subtitles") or {}).get(choice[1]) or {}
        sub_path = Path(req["filepath"]) if req.get("filepath") else None
        if sub_path and sub_path.exists():
            subtitles = {"kind": choice[0], "lang": choice[1], "file": str(sub_path.relative_to(item_dir))}

    caption = info.get("description") or first.get("description") or ""
    author_src = info if (info.get("channel") or info.get("uploader_id")) else first
    handle, author_name = _handle(author_src, ref.platform)
    if ref.platform == "instagram":
        first_line = next((ln.strip() for ln in caption.splitlines() if ln.strip()), "")
        title = first_line[:120] or info.get("title") or ref.video_id
    else:
        title = info.get("title") or ref.video_id

    durations = [m["duration"] for m in media if m["duration"] is not None]
    result = {
        "platform": ref.platform,
        "video_id": ref.video_id,
        "canonical_url": ref.canonical_url,
        "title": title,
        "author_handle": handle,
        "author_name": author_name,
        "upload_date": info.get("upload_date") or first.get("upload_date"),
        "language": info.get("language"),
        "caption": caption,
        "links": LINK_RE.findall(caption),
        "hashtags": HASHTAG_RE.findall(caption),
        "mentions": MENTION_RE.findall(caption),
        "tags": info.get("tags") or [],
        "is_carousel": is_carousel,
        "duration": round(sum(durations), 2) if durations else None,
        "media": media,
        "subtitles": subtitles,
        "warnings": ylog.warnings[:20],
    }
    (item_dir / "download.json").write_text(json.dumps(result, ensure_ascii=False, indent=2))
    return result


def ytdlp_version() -> tuple[str, int | None]:
    """yt-dlp version and its age in days (versions are dates). Instagram and YouTube change often: an old
    yt-dlp is the first suspect when downloads start failing."""
    from datetime import datetime

    from yt_dlp.version import __version__

    try:
        released = datetime.strptime(__version__[:10], "%Y.%m.%d")
    except ValueError:
        return __version__, None
    return __version__, (datetime.now() - released).days
