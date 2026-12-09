"""Managed block in the user's crontab.

The schedule comes from config.yaml (schedule.collect, schedule.transcribe) unless the control panel saved one in
the state (settings key "schedule"): that one wins until it is reset. Every expression is validated before it can
reach the crontab.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from typing import Any

from .config import Config

BEGIN = "# >>> lazareel (managed: change it from the panel, or in config.yaml then run lazareel cron install) >>>"
BEGIN_PREFIX = "# >>> lazareel"
END = "# <<< lazareel <<<"
SCHEDULE_KEY = "schedule"
JOBS = ("collect", "transcribe")
# minute, hour, day of month, month, day of week
FIELD_RANGES = ((0, 59), (0, 23), (1, 31), (1, 12), (0, 7))
FIELD_RE = re.compile(r"^[0-9*,/\-]+$")
PART_RE = re.compile(r"^(\*|\d+|\d+-\d+)(?:/(\d+))?$")


def validate_expr(expr: Any) -> str:
    """A five-field cron time expression with digits and * , / - only; returns it normalised."""
    if not isinstance(expr, str) or any(c in expr for c in "\n\r%"):
        raise ValueError(f"invalid cron expression: {expr!r}")
    fields = expr.split()
    if len(fields) != 5:
        raise ValueError(f"a cron expression has 5 fields: {expr!r}")
    for field, (low, high) in zip(fields, FIELD_RANGES):
        if not FIELD_RE.match(field):
            raise ValueError(f"invalid cron field {field!r} in {expr!r}")
        for part in field.split(","):
            m = PART_RE.match(part)
            if not m:
                raise ValueError(f"invalid cron field {field!r} in {expr!r}")
            base, step = m.groups()
            if step is not None and not 1 <= int(step) <= high:
                raise ValueError(f"invalid step in {field!r}")
            if base != "*":
                numbers = [int(n) for n in base.split("-")]
                if any(not low <= n <= high for n in numbers) or numbers != sorted(numbers):
                    raise ValueError(f"value out of range in {field!r} ({low}-{high})")
    return " ".join(fields)


def _values(field: str, low: int, high: int) -> set[int]:
    values: set[int] = set()
    for part in field.split(","):
        base, step = PART_RE.match(part).groups()
        if base == "*":
            start, end = low, high
        elif "-" in base:
            start, end = (int(n) for n in base.split("-"))
        else:
            start = int(base)
            end = high if step else start  # "5/10": from 5 on, every 10
        values.update(range(start, end + 1, int(step or 1)))
    return values


def next_run(exprs: list[str], now: float, horizon_days: int = 8) -> float | None:
    """Epoch seconds of the next minute that matches one of the (validated) expressions, local time."""
    from datetime import datetime, timedelta

    parsed = []
    for expr in exprs:
        fields = validate_expr(expr).split()
        minute, hour, dom, month, dow = (_values(f, lo, hi) for f, (lo, hi) in zip(fields, FIELD_RANGES))
        if 7 in dow:
            dow = (dow - {7}) | {0}
        either = not fields[2].startswith("*") and not fields[4].startswith("*")  # cron: day of month OR weekday
        parsed.append((minute, hour, dom, month, dow, either))
    if not parsed:
        return None
    current = datetime.fromtimestamp(now).replace(second=0, microsecond=0) + timedelta(minutes=1)
    for _ in range(horizon_days * 24 * 60):
        weekday = (current.weekday() + 1) % 7  # cron: 0 is Sunday
        for minute, hour, dom, month, dow, either in parsed:
            if current.minute in minute and current.hour in hour and current.month in month:
                day_ok = (current.day in dom or weekday in dow) if either else (current.day in dom and weekday in dow)
                if day_ok:
                    return current.timestamp()
        current += timedelta(minutes=1)
    return None


def validate_schedule(schedule: Any) -> dict[str, list[str]]:
    if not isinstance(schedule, dict):
        raise ValueError("schedule must be an object")
    out = {}
    for job in JOBS:
        exprs = schedule.get(job) or []
        if not isinstance(exprs, list) or len(exprs) > 24:
            raise ValueError(f"schedule.{job} must be a list of at most 24 expressions")
        out[job] = [validate_expr(e) for e in exprs]
    return out


def effective_schedule(cfg: Config, state: Any) -> tuple[dict[str, list[str]], str]:
    """(schedule, source): the panel's saved schedule if any and valid, otherwise config.yaml."""
    raw = state.get_setting(SCHEDULE_KEY) if state is not None else None
    if raw:
        try:
            return validate_schedule(json.loads(raw)), "panel"
        except (ValueError, json.JSONDecodeError):
            pass
    return validate_schedule({"collect": list(cfg.schedule_collect), "transcribe": list(cfg.schedule_transcribe)}), "config"


def build_block(cfg: Config, schedule: dict[str, list[str]]) -> str:
    uv = shutil.which("uv") or os.path.expanduser("~/.local/bin/uv")
    home = os.path.expanduser("~")
    path = f"{home}/.local/bin:/usr/local/bin:/usr/bin:/bin"
    log = cfg.logs_dir / "cron.log"
    base = f'cd "{cfg.project_dir}" && PATH="{path}" "{uv}" run --frozen lazareel --config "{cfg.config_path}"'
    lines = [BEGIN]
    lines += [f"{validate_expr(e)} {base} run >> \"{log}\" 2>&1" for e in schedule["collect"]]
    lines += [f"{validate_expr(e)} {base} transcribe >> \"{log}\" 2>&1" for e in schedule["transcribe"]]
    lines.append(END)
    return "\n".join(lines)


def current_crontab() -> str:
    proc = subprocess.run(["crontab", "-l"], capture_output=True, text=True)
    return proc.stdout if proc.returncode == 0 else ""


def replace_block(crontab: str, block: str) -> str:
    """Swap the managed block (any earlier header wording) and keep every other line of the crontab."""
    out, skipping = [], False
    for line in crontab.splitlines():
        if line.startswith(BEGIN_PREFIX):
            skipping = True
            continue
        if line == END:
            skipping = False
            continue
        if not skipping:
            out.append(line)
    while out and not out[-1].strip():
        out.pop()
    return "\n".join([*out, "", block, ""]) if out else block + "\n"


def install(cfg: Config, state: Any = None) -> str:
    cfg.logs_dir.mkdir(parents=True, exist_ok=True)
    schedule, _ = effective_schedule(cfg, state)
    new = replace_block(current_crontab(), build_block(cfg, schedule))
    subprocess.run(["crontab", "-"], input=new, text=True, check=True)
    return new
