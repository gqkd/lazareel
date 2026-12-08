"""Thin wrapper over the `gh` CLI (already authenticated on this machine)."""

from __future__ import annotations

import json
import subprocess
from typing import Any


class GhError(RuntimeError):
    pass


def _gh(args: list[str], *, stdin: str | None = None, timeout: int = 120) -> str:
    proc = subprocess.run(["gh", *args], input=stdin, capture_output=True, text=True, timeout=timeout)
    if proc.returncode != 0:
        raise GhError(f"gh {' '.join(args[:2])} failed: {proc.stderr.strip()[:500]}")
    return proc.stdout


class GitHub:
    def __init__(self, repo: str):
        self.repo = repo

    def open_issues(self, limit: int = 200) -> list[dict[str, Any]]:
        out = _gh(
            [
                "issue", "list", "--repo", self.repo, "--state", "open", "--limit", str(limit),
                "--json", "number,title,body,labels,author,createdAt,url",
            ]
        )
        return json.loads(out)

    def issue(self, number: int) -> dict[str, Any]:
        out = _gh(["issue", "view", str(number), "--repo", self.repo, "--json", "number,state,labels,comments,url"])
        return json.loads(out)

    def has_comment_marker(self, number: int, marker: str) -> bool:
        return any(marker in (c.get("body") or "") for c in self.issue(number).get("comments", []))

    def comment(self, number: int, body: str) -> None:
        _gh(["issue", "comment", str(number), "--repo", self.repo, "--body-file", "-"], stdin=body)

    def comment_once(self, number: int, marker: str, body: str) -> bool:
        """Post body (which must contain marker) unless a comment with the marker exists."""
        if self.has_comment_marker(number, marker):
            return False
        self.comment(number, body)
        return True

    def close(self, number: int) -> None:
        if self.issue(number).get("state", "").upper() == "OPEN":
            _gh(["issue", "close", str(number), "--repo", self.repo, "--reason", "completed"])

    def reopen(self, number: int) -> None:
        if self.issue(number).get("state", "").upper() != "OPEN":
            _gh(["issue", "reopen", str(number), "--repo", self.repo])

    def add_label(self, number: int, label: str) -> None:
        _gh(["issue", "edit", str(number), "--repo", self.repo, "--add-label", label])

    def remove_label(self, number: int, label: str) -> None:
        _gh(["issue", "edit", str(number), "--repo", self.repo, "--remove-label", label])

    def ensure_label(self, name: str, color: str, description: str) -> None:
        _gh(["label", "create", name, "--repo", self.repo, "--color", color, "--description", description, "--force"])

    def repo_exists(self) -> bool:
        try:
            _gh(["repo", "view", self.repo, "--json", "name"])
            return True
        except GhError:
            return False

    def clone(self, dest: str) -> None:
        _gh(["repo", "clone", self.repo, dest], timeout=600)
