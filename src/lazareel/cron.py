"""Managed block in the user's crontab, generated from config.schedule."""

from __future__ import annotations

import os
import shutil
import subprocess

from .config import Config

BEGIN = "# >>> lazareel (managed, edit config.yaml then run: lazareel cron install) >>>"
END = "# <<< lazareel <<<"


def build_block(cfg: Config) -> str:
    uv = shutil.which("uv") or os.path.expanduser("~/.local/bin/uv")
    home = os.path.expanduser("~")
    path = f"{home}/.local/bin:/usr/local/bin:/usr/bin:/bin"
    log = cfg.logs_dir / "cron.log"
    base = f'cd "{cfg.project_dir}" && PATH="{path}" "{uv}" run --frozen lazareel --config "{cfg.config_path}"'
    lines = [BEGIN]
    lines += [f"{expr} {base} run >> \"{log}\" 2>&1" for expr in cfg.schedule_collect]
    lines += [f"{expr} {base} transcribe >> \"{log}\" 2>&1" for expr in cfg.schedule_transcribe]
    lines.append(END)
    return "\n".join(lines)


def current_crontab() -> str:
    proc = subprocess.run(["crontab", "-l"], capture_output=True, text=True)
    return proc.stdout if proc.returncode == 0 else ""


def replace_block(crontab: str, block: str) -> str:
    out, skipping = [], False
    for line in crontab.splitlines():
        if line == BEGIN:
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


def install(cfg: Config) -> str:
    cfg.logs_dir.mkdir(parents=True, exist_ok=True)
    new = replace_block(current_crontab(), build_block(cfg))
    subprocess.run(["crontab", "-"], input=new, text=True, check=True)
    return new
