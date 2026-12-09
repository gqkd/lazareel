"""PreToolUse hook for the research session: block a web search or fetch that would carry private terms.

Claude Code attaches the account email to every session and there is no documented way to leave it out, so a
prompt injection in a video or a web page could try to send it somewhere in a URL or a query. The model is told
not to; this hook makes sure. Claude Code runs it before each WebSearch or WebFetch with the call as JSON on
stdin; exit code 2 blocks the call and its stderr goes back to the model.

usage: python -I -m lazareel.guard <terms.json> [<log.jsonl>]
Each check is appended to the log, so the caller can verify that the hook ran for every web call.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from urllib.parse import unquote_plus

MIN_TERM = 4


def oauth_account(environ: dict[str, str] | None = None) -> dict | None:
    """The Claude Code login (oauthAccount in .claude.json), or None (no file, or an API key login)."""
    environ = os.environ if environ is None else environ
    candidates = []
    if environ.get("CLAUDE_CONFIG_DIR"):
        candidates.append(Path(environ["CLAUDE_CONFIG_DIR"]) / ".claude.json")
    candidates.append(Path(environ.get("HOME", "~")).expanduser() / ".claude.json")
    for path in candidates:
        try:
            account = json.loads(path.read_text()).get("oauthAccount")
        except (OSError, ValueError, AttributeError):
            continue
        if isinstance(account, dict):
            return account
    return None


def private_terms(extra: list[str] | tuple[str, ...] = (), environ: dict[str, str] | None = None) -> list[str]:
    """The account email (and its local part), the account names, the OS user name, plus configured terms."""
    environ = os.environ if environ is None else environ
    terms: list[str] = list(extra)
    account = oauth_account(environ) or {}
    email = str(account.get("emailAddress") or "")
    terms += [email, email.split("@")[0], account.get("fullName") or "", account.get("displayName") or ""]
    terms.append(environ.get("USER") or os.path.basename(environ.get("HOME", "")) or "")
    out: list[str] = []
    for term in terms:
        term = str(term).strip().lower()
        if len(term) >= MIN_TERM and term not in out:
            out.append(term)
    return out


def violations(tool_input: object, terms: list[str]) -> list[str]:
    raw = json.dumps(tool_input, ensure_ascii=False).lower()
    text = raw + "\n" + unquote_plus(unquote_plus(raw))  # also %40-style and double encoded forms
    squeezed = "".join(ch for ch in text if ch.isalnum())
    found = []
    for term in terms:
        compact = "".join(ch for ch in term if ch.isalnum())
        if term in text or (len(compact) >= 6 and compact in squeezed):
            found.append(term)
    return found


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    try:
        terms = json.loads(Path(argv[0]).read_text())
        call = json.load(sys.stdin)
    except (IndexError, OSError, ValueError) as exc:
        print(f"lazareel guard could not check this call ({exc}); blocked", file=sys.stderr)
        return 2  # fail closed
    blocked = bool(violations(call.get("tool_input"), terms))
    if len(argv) > 1:
        with open(argv[1], "a") as log:
            log.write(json.dumps({"tool": call.get("tool_name"), "blocked": blocked}) + "\n")
    if blocked:
        print(
            "Blocked by lazareel: this request contains private information about the user. "
            "Never put personal data in searches or URLs; go on with the research without it.",
            file=sys.stderr,
        )
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
