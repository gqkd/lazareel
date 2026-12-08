"""Find and canonicalize supported video URLs (Instagram, YouTube)."""

from __future__ import annotations

import re
from dataclasses import dataclass
from urllib.parse import parse_qs, urlparse

URL_RE = re.compile(r"https?://[^\s<>\"'`)\]]+", re.IGNORECASE)

IG_HOSTS = {"instagram.com", "www.instagram.com", "m.instagram.com"}
IG_PATH = re.compile(r"^/(?:[A-Za-z0-9._]{1,30}/)?(reel|reels|p|tv)/([A-Za-z0-9_-]{5,64})(?:/|$)")

YT_HOSTS = {"youtube.com", "www.youtube.com", "m.youtube.com", "music.youtube.com"}
YT_PATH = re.compile(r"^/(?:shorts|live|embed|v)/([^/?#]+)")
YT_ID = re.compile(r"^[A-Za-z0-9_-]{11}$")


@dataclass(frozen=True)
class VideoRef:
    platform: str  # "instagram" | "youtube"
    kind: str  # "reel" | "p" | "tv" | "video"
    video_id: str
    canonical_url: str

    @property
    def key(self) -> str:
        return f"{self.platform}_{self.video_id}"


def parse_url(url: str) -> VideoRef | None:
    """Return a VideoRef for a supported URL, else None. Query strings are dropped."""
    try:
        u = urlparse(url.strip())
    except ValueError:
        return None
    if u.scheme not in ("http", "https"):
        return None
    host = (u.hostname or "").lower()

    if host in IG_HOSTS:
        m = IG_PATH.match(u.path)
        if not m:
            return None
        kind = "reel" if m.group(1) == "reels" else m.group(1)
        code = m.group(2)
        return VideoRef("instagram", kind, code, f"https://www.instagram.com/{kind}/{code}/")

    vid = None
    if host == "youtu.be":
        vid = u.path.strip("/").split("/")[0]
    elif host in YT_HOSTS:
        if u.path.rstrip("/") == "/watch":
            vid = (parse_qs(u.query).get("v") or [None])[0]
        else:
            m = YT_PATH.match(u.path)
            vid = m.group(1) if m else None
    if vid and YT_ID.match(vid):
        return VideoRef("youtube", "video", vid, f"https://www.youtube.com/watch?v={vid}")
    return None


def find_first(text: str | None) -> VideoRef | None:
    """First supported URL in free text (issue title and body)."""
    for m in URL_RE.finditer(text or ""):
        ref = parse_url(m.group(0).rstrip(".,;:!?"))
        if ref:
            return ref
    return None
