"""Write an item into the vault clone, regenerate INDEX.md, commit and push.

Every operation is idempotent so a crash at any point can be re-run safely:
files are overwritten, commit only when something changed, push is a no-op when
up to date, comments carry a marker and are posted once, close only when open.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .config import Categories, Config
from .gh import GitHub
from .report import set_category_line
from .state import Item
from .texts import t

MARK_REPORT = "<!-- lazareel:report -->"
MARK_DUPLICATE = "<!-- lazareel:duplicate -->"
MARK_UNSUPPORTED = "<!-- lazareel:unsupported -->"
MARK_FAILED = "<!-- lazareel:failed -->"

PUBLISHED_FILES = ("transcript.md", "transcript.srt", "analisi_video.md", "report.md")
PUBLISHED_DIRS = ("frames",)


def report_marker(run: int) -> str:
    """First publication uses the plain marker; each reprocess gets its own, so it is announced once."""
    return MARK_REPORT if run <= 1 else f"<!-- lazareel:report:{run} -->"


def safe_part(value: str | None, maxlen: int = 40) -> str:
    """Whitelist for path components built from platform metadata (untrusted)."""
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "-", value or "")
    cleaned = cleaned.strip("-._")[:maxlen].strip("-._")
    return cleaned


def folder_for(issue_created_at: str, handle: str | None, video_id: str) -> str:
    created = datetime.fromisoformat(issue_created_at.replace("Z", "+00:00")).astimezone()
    name = f"{created:%Y-%m-%d}_{safe_part(handle) or 'unknown'}_{safe_part(video_id) or 'video'}"
    return f"{created:%Y}/{created:%m}/{name}"


def cell(value: Any, maxlen: int = 100) -> str:
    """Make untrusted text safe for a markdown table cell."""
    text = " ".join(str(value or "").split())
    if len(text) > maxlen:
        text = text[: maxlen - 1].rstrip() + "…"
    for char in ("\\", "|", "[", "]", "`", "*", "_"):
        text = text.replace(char, "\\" + char)
    return text.replace("<", "&lt;").replace(">", "&gt;")


def build_meta(
    item: Item, dl: dict[str, Any], transcript: dict[str, Any] | None, extra: dict[str, Any] | None = None
) -> dict[str, Any]:
    upload = dl.get("upload_date")
    return {
        "url": dl["canonical_url"],
        "platform": dl["platform"],
        "id": dl["video_id"],
        "author": dl.get("author_handle"),
        "author_name": dl.get("author_name"),
        "title": dl.get("title"),
        "upload_date": f"{upload[:4]}-{upload[4:6]}-{upload[6:]}" if upload and len(upload) == 8 else upload,
        "duration_s": dl.get("duration"),
        "caption": dl.get("caption"),
        "links": dl.get("links", []),
        "hashtags": dl.get("hashtags", []),
        "mentions": dl.get("mentions", []),
        "label": item.label,
        "issue": {"number": item.issue, "url": item.issue_url},
        "shared_at": item.issue_created_at,
        "processed_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "carousel": dl.get("is_carousel", False),
        "media": [{k: m[k] for k in ("index", "duration", "has_audio", "width", "height")} for m in dl.get("media", [])],
        "transcript": {
            "source": (transcript or {}).get("source"),
            "language": (transcript or {}).get("language"),
        },
        "report": {"title": None, "verdict": None},
        **(extra or {}),
    }


def index_table(rows: list[tuple[str, dict[str, Any]]], lang: str) -> list[str]:
    lines = [t(lang, "index_columns"), "|---|---|---|---|---|"]
    for folder, meta in rows:
        report = meta.get("report") or {}
        date = (meta.get("shared_at") or "")[:10]
        title = report.get("title") or meta.get("title") or meta.get("id")
        verdict = report.get("verdict") or t(lang, "na")
        link = f"[{t(lang, 'open')}]({folder}/report.md)"
        lines.append(f"| {cell(date)} | {cell(meta.get('label'))} | {cell(title)} | {cell(verdict)} | {link} |")
    return lines


def render_index(metas: list[tuple[str, dict[str, Any]]], lang: str, categories: Categories | None = None) -> str:
    """One table, newest first; with categories, one section per category in the order of config.yaml."""
    lines = [f"# {t(lang, 'index_title')}", ""]
    if not metas:
        return "\n".join(lines + [t(lang, "index_empty"), ""])
    rows = sorted(metas, key=lambda fm: (fm[1].get("shared_at") or "", fm[0]), reverse=True)
    if not categories or not categories.enabled:
        return "\n".join(lines + index_table(rows, lang) + [""])
    for name in categories.names:
        section = [fm for fm in rows if categories.resolve(fm[1].get("category")) == name]
        if section:
            lines += [f"## {cell(name, 60)} ({len(section)})", "", *index_table(section, lang), ""]
    return "\n".join(lines)


class Vault:
    def __init__(self, cfg: Config, gh: GitHub):
        self.cfg = cfg
        self.gh = gh
        self.dir = cfg.vault_dir

    def git(self, *args: str, check: bool = True) -> subprocess.CompletedProcess:
        proc = subprocess.run(["git", "-C", str(self.dir), *args], capture_output=True, text=True, timeout=300)
        if check and proc.returncode != 0:
            raise RuntimeError(f"git {' '.join(args[:2])} failed: {proc.stderr.strip()[:500]}")
        return proc

    def ensure(self) -> None:
        if (self.dir / ".git").exists():
            return
        self.dir.parent.mkdir(parents=True, exist_ok=True)
        self.gh.clone(str(self.dir))

    def sync(self) -> None:
        self.git("pull", "--ff-only", "--quiet")

    def report_url(self, folder: str) -> str:
        return f"https://github.com/{self.cfg.vault_repo}/blob/{self.cfg.vault_branch}/{folder}/report.md"

    def write_item(self, folder: str, item_dir: Path, meta: dict[str, Any]) -> None:
        dest = self.dir / folder
        dest.mkdir(parents=True, exist_ok=True)
        meta_path = dest / "meta.json"
        if meta_path.exists():  # keep the first processing time so a re-publish makes no spurious commit
            try:
                meta["processed_at"] = json.loads(meta_path.read_text()).get("processed_at") or meta["processed_at"]
            except (OSError, json.JSONDecodeError):
                pass
        meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n")
        for name in PUBLISHED_FILES:  # mirror the item dir: a file that is gone locally goes from the vault too
            src = item_dir / name
            if src.exists():
                shutil.copyfile(src, dest / name)
            elif (dest / name).exists():
                (dest / name).unlink()
        for name in PUBLISHED_DIRS:
            src_dir, dest_dir = item_dir / name, dest / name
            wanted = {p.name for p in src_dir.glob("*.jpg")} if src_dir.is_dir() else set()
            if dest_dir.is_dir():
                for old in dest_dir.iterdir():
                    if old.name not in wanted:
                        old.unlink()
            if wanted:
                dest_dir.mkdir(exist_ok=True)
                for fname in wanted:
                    shutil.copyfile(src_dir / fname, dest_dir / fname)
            elif dest_dir.is_dir():
                dest_dir.rmdir()

    def write_index(self) -> None:
        metas = []
        for path in sorted(self.dir.glob("[0-9][0-9][0-9][0-9]/[0-9][0-9]/*/meta.json")):
            try:
                metas.append((str(path.parent.relative_to(self.dir)), json.loads(path.read_text())))
            except (OSError, json.JSONDecodeError):
                continue
        (self.dir / "INDEX.md").write_text(render_index(metas, self.cfg.report_language, self.cfg.categories))

    def apply_categories(self, items: list[Item]) -> list[str]:
        """Bring meta.json and the report header of every published reel in line with its category in the state
        (the local copy of report.md too, so a later publish keeps it). Returns the vault folders changed."""
        cats, lang = self.cfg.categories, self.cfg.report_language
        changed = []
        for item in items:
            meta_path = self.dir / item.folder / "meta.json" if item.folder else None
            if not cats.enabled or not meta_path or not meta_path.exists():
                continue
            category = cats.resolve(item.category)
            dirty = False
            try:
                meta = json.loads(meta_path.read_text())
            except (OSError, json.JSONDecodeError):
                continue
            if meta.get("category") != category:
                meta["category"] = category
                meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n")
                dirty = True
            local = self.cfg.items_dir / item.key / "report.md" if item.platform else None
            for path in (meta_path.parent / "report.md", local):
                if path and path.exists():
                    text = path.read_text()
                    updated = set_category_line(text, lang, category)
                    if updated != text:
                        path.write_text(updated)
                        dirty = dirty or path.parent == meta_path.parent
            if dirty:
                changed.append(item.folder)
        return changed

    def commit_and_push(self, paths: list[str], message: str, push_unchanged: bool = True) -> bool:
        """Commit the paths if they changed and push; push_unchanged=False skips the push when nothing changed.
        Returns whether a commit was made."""
        self.git("add", "--", *paths)
        committed = self.git("diff", "--cached", "--quiet", check=False).returncode != 0
        if committed:
            self.git("commit", "--quiet", "-m", message)
        if committed or push_unchanged:
            self.git("push", "--quiet", "origin", self.cfg.vault_branch)
        return committed

    def publish(self, item: Item, item_dir: Path, dl: dict[str, Any], extra: dict[str, Any] | None = None) -> str:
        transcript_path = item_dir / "transcript.json"
        transcript = json.loads(transcript_path.read_text()) if transcript_path.exists() else None
        folder = item.folder or folder_for(item.issue_created_at, dl.get("author_handle"), dl["video_id"])
        self.sync()
        existed = (self.dir / folder / "meta.json").exists()
        self.write_item(folder, item_dir, build_meta(item, dl, transcript, extra))
        self.write_index()
        self.commit_and_push([folder, "INDEX.md"], f"{'update' if existed else 'add'} {folder}")
        lang = self.cfg.report_language
        url = self.report_url(folder)
        marker = report_marker(item.runs)
        text = t(lang, "report_ready" if item.runs <= 1 else "report_updated", folder=folder, url=url)
        self.gh.comment_once(item.issue, marker, f"{text}\n\n{marker}")
        self.gh.close(item.issue)
        return folder
