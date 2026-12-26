"""Per-issue pipeline state in SQLite.

items: one row per GitHub issue.
  status: active | done | failed | duplicate | unsupported | closed (issue closed by hand)
steps: one row per (issue, step).
  status: pending | running | waiting | done | failed | skipped (optional step not done: over threshold or given up)
  'failed' means the last attempt failed; it is retried while attempts < max.
  'waiting' is used by the transcribe step: queued for the heavy whisper job.
"""

from __future__ import annotations

import json
import sqlite3
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

SCHEMA = """
CREATE TABLE IF NOT EXISTS items (
    issue INTEGER PRIMARY KEY,
    issue_url TEXT,
    issue_created_at TEXT,
    source_url TEXT,
    platform TEXT,
    video_id TEXT,
    canonical_url TEXT,
    label TEXT,
    folder TEXT,
    status TEXT NOT NULL DEFAULT 'active',
    duplicate_of INTEGER,
    failure_commented INTEGER NOT NULL DEFAULT 0,
    runs INTEGER NOT NULL DEFAULT 1,
    created_at REAL,
    updated_at REAL
);
CREATE INDEX IF NOT EXISTS items_video ON items(platform, video_id);
CREATE TABLE IF NOT EXISTS steps (
    issue INTEGER NOT NULL,
    step TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending',
    attempts INTEGER NOT NULL DEFAULT 0,
    last_error TEXT,
    data TEXT,
    updated_at REAL,
    PRIMARY KEY (issue, step)
);
CREATE TABLE IF NOT EXISTS settings (
    key TEXT PRIMARY KEY,
    value TEXT
);
CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts REAL NOT NULL,
    kind TEXT NOT NULL,
    issue INTEGER,
    message TEXT NOT NULL
);
"""

MIGRATIONS = {
    # column added after the first release of the schema
    ("items", "runs"): "ALTER TABLE items ADD COLUMN runs INTEGER NOT NULL DEFAULT 1",
    ("items", "category"): "ALTER TABLE items ADD COLUMN category TEXT",
    ("items", "category_manual"): "ALTER TABLE items ADD COLUMN category_manual INTEGER NOT NULL DEFAULT 0",
}


@dataclass
class Item:
    issue: int
    issue_url: str
    issue_created_at: str
    source_url: str | None
    platform: str | None
    video_id: str | None
    canonical_url: str | None
    label: str
    folder: str | None
    status: str
    duplicate_of: int | None
    failure_commented: bool
    runs: int
    category: str | None = None  # one of the user's categories (config categories.items)
    category_manual: bool = False  # set by the user: a new report or a classification keeps it

    @property
    def key(self) -> str:
        return f"{self.platform}_{self.video_id}"


@dataclass
class Step:
    issue: int
    step: str
    status: str
    attempts: int
    last_error: str | None
    data: dict[str, Any]


class State:
    def __init__(self, db_path: Path):
        db_path.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(db_path, timeout=30, isolation_level=None)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("PRAGMA busy_timeout=30000")
        self.db.executescript(SCHEMA)
        for (table, column), sql in MIGRATIONS.items():
            cols = {r["name"] for r in self.db.execute(f"PRAGMA table_info({table})")}
            if column not in cols:
                self.db.execute(sql)

    def close(self) -> None:
        self.db.close()

    # items

    def get_item(self, issue: int) -> Item | None:
        row = self.db.execute("SELECT * FROM items WHERE issue = ?", (issue,)).fetchone()
        return _item(row) if row else None

    def add_item(self, **fields: Any) -> Item:
        now = time.time()
        fields.setdefault("status", "active")
        fields["created_at"] = fields["updated_at"] = now
        cols = ", ".join(fields)
        marks = ", ".join("?" for _ in fields)
        self.db.execute(f"INSERT INTO items ({cols}) VALUES ({marks})", tuple(fields.values()))
        return self.get_item(fields["issue"])

    def update_item(self, issue: int, **fields: Any) -> None:
        fields["updated_at"] = time.time()
        sets = ", ".join(f"{k} = ?" for k in fields)
        self.db.execute(f"UPDATE items SET {sets} WHERE issue = ?", (*fields.values(), issue))

    def delete_item(self, issue: int) -> None:
        self.db.execute("DELETE FROM steps WHERE issue = ?", (issue,))
        self.db.execute("DELETE FROM items WHERE issue = ?", (issue,))

    def items(self, status: str | None = None) -> list[Item]:
        if status:
            rows = self.db.execute("SELECT * FROM items WHERE status = ? ORDER BY issue", (status,))
        else:
            rows = self.db.execute("SELECT * FROM items ORDER BY issue")
        return [_item(r) for r in rows]

    def same_video(self, platform: str, video_id: str, exclude_issue: int) -> list[Item]:
        rows = self.db.execute(
            "SELECT * FROM items WHERE platform = ? AND video_id = ? AND issue != ? ORDER BY issue",
            (platform, video_id, exclude_issue),
        )
        return [_item(r) for r in rows]

    # steps

    def get_step(self, issue: int, step: str) -> Step:
        row = self.db.execute("SELECT * FROM steps WHERE issue = ? AND step = ?", (issue, step)).fetchone()
        if not row:
            return Step(issue, step, "pending", 0, None, {})
        return Step(row["issue"], row["step"], row["status"], row["attempts"], row["last_error"], json.loads(row["data"] or "{}"))

    def steps_for(self, issue: int) -> dict[str, Step]:
        rows = self.db.execute("SELECT step FROM steps WHERE issue = ?", (issue,))
        return {r["step"]: self.get_step(issue, r["step"]) for r in rows}

    def set_step(
        self,
        issue: int,
        step: str,
        status: str,
        *,
        error: str | None = None,
        data: dict[str, Any] | None = None,
        add_attempt: bool = False,
    ) -> Step:
        current = self.get_step(issue, step)
        attempts = current.attempts + (1 if add_attempt else 0)
        merged = {**current.data, **(data or {})}
        self.db.execute(
            """INSERT INTO steps (issue, step, status, attempts, last_error, data, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?)
               ON CONFLICT(issue, step) DO UPDATE SET
                 status = excluded.status, attempts = excluded.attempts,
                 last_error = excluded.last_error, data = excluded.data, updated_at = excluded.updated_at""",
            (issue, step, status, attempts, error, json.dumps(merged), time.time()),
        )
        return self.get_step(issue, step)

    def reset_running(self, steps: list[str], to: str) -> int:
        marks = ", ".join("?" for _ in steps)
        cur = self.db.execute(
            f"UPDATE steps SET status = ?, updated_at = ? WHERE status = 'running' AND step IN ({marks})",
            (to, time.time(), *steps),
        )
        return cur.rowcount

    def steps_with_status(self, step: str, statuses: tuple[str, ...]) -> list[Step]:
        marks = ", ".join("?" for _ in statuses)
        rows = self.db.execute(
            f"SELECT s.issue FROM steps s JOIN items i ON i.issue = s.issue "
            f"WHERE s.step = ? AND s.status IN ({marks}) AND i.status = 'active' ORDER BY s.issue",
            (step, *statuses),
        )
        return [self.get_step(r["issue"], step) for r in rows]

    def reset_steps(self, issue: int, steps: list[str]) -> None:
        marks = ", ".join("?" for _ in steps)
        self.db.execute(
            f"UPDATE steps SET status = 'pending', attempts = 0, last_error = NULL, data = NULL, updated_at = ? "
            f"WHERE issue = ? AND step IN ({marks})",
            (time.time(), issue, *steps),
        )

    def reset_for_retry(self, issue: int) -> None:
        now = time.time()
        self.db.execute(
            "UPDATE steps SET status = 'pending', attempts = 0, last_error = NULL, updated_at = ? "
            "WHERE issue = ? AND status IN ('failed', 'running')",
            (now, issue),
        )
        self.db.execute(
            "UPDATE items SET status = 'active', failure_commented = 0, updated_at = ? WHERE issue = ?",
            (now, issue),
        )

    # events (read by the control panel to notify the user)

    def add_event(self, kind: str, message: str, issue: int | None = None) -> None:
        self.db.execute(
            "INSERT INTO events (ts, kind, issue, message) VALUES (?, ?, ?, ?)", (time.time(), kind, issue, message)
        )

    def recent_events(self, limit: int = 10, after_id: int = 0) -> list[sqlite3.Row]:
        return list(
            self.db.execute("SELECT * FROM events WHERE id > ? ORDER BY id DESC LIMIT ?", (after_id, limit))
        )

    # settings (used by the control panel later)

    def get_setting(self, key: str, default: str | None = None) -> str | None:
        row = self.db.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
        return row["value"] if row else default

    def set_setting(self, key: str, value: str) -> None:
        self.db.execute(
            "INSERT INTO settings (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            (key, value),
        )


def _item(row: sqlite3.Row) -> Item:
    return Item(
        issue=row["issue"],
        issue_url=row["issue_url"],
        issue_created_at=row["issue_created_at"],
        source_url=row["source_url"],
        platform=row["platform"],
        video_id=row["video_id"],
        canonical_url=row["canonical_url"],
        label=row["label"],
        folder=row["folder"],
        status=row["status"],
        duplicate_of=row["duplicate_of"],
        failure_commented=bool(row["failure_commented"]),
        runs=row["runs"],
        category=row["category"],
        category_manual=bool(row["category_manual"]),
    )
