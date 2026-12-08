"""lazareel command line."""

from __future__ import annotations

import argparse
import logging
import os
import sys
import time
from logging.handlers import RotatingFileHandler
from pathlib import Path

from . import cron
from .config import Config, load_config
from .gh import GitHub
from .locks import try_lock
from .pipeline import CLAUDE_PAUSE_KEY, GEMINI_PAUSE_KEY, STEPS, Pipeline, claude_paused_until, gemini_pauses
from .state import State

log = logging.getLogger("lazareel")


def setup_logging(cfg: Config, verbose: bool) -> None:
    cfg.logs_dir.mkdir(parents=True, exist_ok=True)
    fmt = logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s")
    root = logging.getLogger()
    root.setLevel(logging.DEBUG if verbose else logging.INFO)
    console = logging.StreamHandler(sys.stderr)
    console.setFormatter(fmt)
    logfile = RotatingFileHandler(cfg.logs_dir / "lazareel.log", maxBytes=2_000_000, backupCount=5)
    logfile.setFormatter(fmt)
    root.addHandler(console)
    root.addHandler(logfile)
    for noisy in ("faster_whisper", "httpx", "httpx2", "huggingface_hub", "urllib3"):
        logging.getLogger(noisy).setLevel(logging.WARNING)


def make_pipeline(cfg: Config) -> Pipeline:
    return Pipeline(cfg, State(cfg.db_path), GitHub(cfg.vault_repo))


def run_collect(cfg: Config) -> int:
    with try_lock(cfg.locks_dir / "collect.lock") as acquired:
        if not acquired:
            log.info("collect already running, skipping")
            return 0
        summary = make_pipeline(cfg).collect()
        log.info(
            "collect: %(issues)d open issue(s), %(done)d done, %(waiting)d waiting for whisper, %(failed)d failed",
            summary,
        )
    return 0


def cmd_run(cfg: Config, args: argparse.Namespace) -> int:
    return run_collect(cfg)


def cmd_transcribe(cfg: Config, args: argparse.Namespace) -> int:
    with try_lock(cfg.locks_dir / "transcribe.lock") as acquired:
        if not acquired:
            log.info("transcription already running, skipping")
            return 0
        os.nice(19)
        done = make_pipeline(cfg).transcribe()
    if done:
        run_collect(cfg)  # finish light steps for what was just transcribed (skips if collect is busy)
    return 0


def cmd_status(cfg: Config, args: argparse.Namespace) -> int:
    state = State(cfg.db_path)
    items = state.items()
    if not items:
        print("no items yet")
        return 0
    header = f"{'issue':>5}  {'label':<10} {'platform':<9} {'id':<13} {'status':<11} " + " ".join(
        f"{s:<10}" for s in STEPS
    )
    print(header)
    waiting = 0
    for item in items:
        steps = state.steps_for(item.issue)
        cells = []
        for name in STEPS:
            st = steps.get(name)
            text = "-" if not st else st.status + (f"x{st.attempts}" if st.attempts else "")
            cells.append(f"{text:<10}")
            waiting += bool(st and name == "transcribe" and st.status == "waiting" and item.status == "active")
        print(
            f"{item.issue:>5}  {item.label:<10} {item.platform or '-':<9} {(item.video_id or '-')[:13]:<13} "
            f"{item.status:<11} " + " ".join(cells)
        )
        errors = [f"{n}: {s.last_error}" for n, s in steps.items() if s.last_error and s.status == "failed"]
        for err in errors:
            print(f"{'':>7}! {err[:160]}")
    print(f"\nwhisper queue: {waiting} item(s); scheduled at: {', '.join(cfg.schedule_transcribe) or 'never'}")
    pauses = gemini_pauses(state)
    chain = " > ".join(f"{m} (paused until {time.strftime('%Y-%m-%d %H:%M', time.localtime(pauses[m]))})"
                       if m in pauses else m for m in cfg.gemini_models)
    print(f"Gemini models, in order: {chain}")
    claude_until = claude_paused_until(state)
    if claude_until:
        print(f"Claude usage limit: reports paused until {time.strftime('%Y-%m-%d %H:%M', time.localtime(claude_until))}")
    events = state.recent_events(limit=args.events)
    if events:
        print("\nrecent events:")
        for ev in reversed(events):
            print(f"  {time.strftime('%Y-%m-%d %H:%M', time.localtime(ev['ts']))}  {ev['message']}")
    return 0


def cmd_retry(cfg: Config, args: argparse.Namespace) -> int:
    state = State(cfg.db_path)
    gh = GitHub(cfg.vault_repo)
    item = state.get_item(args.issue)
    if not item:
        print(f"issue #{args.issue} is not known yet")
        return 1
    if item.status == "unsupported":
        state.delete_item(args.issue)  # re-ingest from the (edited) issue text
    else:
        state.reset_for_retry(args.issue)
    try:
        gh.remove_label(args.issue, cfg.failed_label)
    except Exception as exc:  # noqa: BLE001
        log.debug("remove label: %s", exc)
    print(f"issue #{args.issue} re-armed; it will be picked up by the next run")
    return 0


def cmd_reprocess(cfg: Config, args: argparse.Namespace) -> int:
    with try_lock(cfg.locks_dir / "collect.lock") as acquired:
        if not acquired:
            print("a collect run is in progress, try again in a minute")
            return 1
        try:
            make_pipeline(cfg).reprocess(args.issue, args.from_step)
        except ValueError as exc:
            print(exc)
            return 1
    print(f"issue #{args.issue} reset from step '{args.from_step}'")
    if args.now:
        return run_collect(cfg)
    print("it will be processed by the next run")
    return 0


def cmd_resume_gemini(cfg: Config, args: argparse.Namespace) -> int:
    State(cfg.db_path).set_setting(GEMINI_PAUSE_KEY, "{}")
    print("Gemini pauses cleared: every model will be tried again at the next run")
    return 0


def cmd_resume_claude(cfg: Config, args: argparse.Namespace) -> int:
    State(cfg.db_path).set_setting(CLAUDE_PAUSE_KEY, "0")
    print("Claude pause cleared: reports will be tried again at the next run")
    return 0


def cmd_setup(cfg: Config, args: argparse.Namespace) -> int:
    for path in (cfg.data_dir, cfg.items_dir, cfg.logs_dir, cfg.locks_dir):
        path.mkdir(parents=True, exist_ok=True)
    State(cfg.db_path).close()
    gh = GitHub(cfg.vault_repo)
    if not gh.repo_exists():
        print(f"vault repo {cfg.vault_repo} not found: create it first (gh repo create {cfg.vault_repo} --private)")
        return 1
    for spec in cfg.labels.values():
        gh.ensure_label(spec.name, spec.color, spec.description)
    gh.ensure_label(cfg.failed_label, "d73a4a", "lazareel could not process this issue")
    make_pipeline(cfg).vault.ensure()
    print(f"data dir: {cfg.data_dir}\nvault clone: {cfg.vault_dir}\nlabels: {', '.join(cfg.labels)} + {cfg.failed_label}")
    return 0


def cmd_cron(cfg: Config, args: argparse.Namespace) -> int:
    if args.action == "show":
        print(cron.build_block(cfg))
    else:
        cron.install(cfg)
        print("crontab updated:\n" + cron.build_block(cfg))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="lazareel")
    parser.add_argument("--config", type=Path, help="path to config.yaml (default: $LAZAREEL_CONFIG or ./config.yaml)")
    parser.add_argument("-v", "--verbose", action="store_true")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("run", help="collect: light steps for every open issue")
    sub.add_parser("transcribe", help="heavy pass: whisper on the queued items, then collect")
    p_status = sub.add_parser("status", help="show items, steps and recent events")
    p_status.add_argument("--events", type=int, default=10, help="how many recent events to show")
    p_retry = sub.add_parser("retry", help="re-arm a failed issue")
    p_retry.add_argument("issue", type=int)
    p_re = sub.add_parser("reprocess", help="redo an item from a step on (reopens its issue)")
    p_re.add_argument("issue", type=int)
    p_re.add_argument("--from", dest="from_step", choices=STEPS, default=STEPS[0])
    p_re.add_argument("--now", action="store_true", help="run collect right away")
    sub.add_parser("resume-claude", help="clear the pause set when the Claude usage limit was reached")
    sub.add_parser("resume-gemini", help="clear the Gemini quota pauses of every model (e.g. after switching to the paid tier)")
    sub.add_parser("setup", help="create data dirs, labels and the vault clone")
    p_cron = sub.add_parser("cron", help="show or install the managed crontab block")
    p_cron.add_argument("action", choices=["show", "install"])
    args = parser.parse_args(argv)

    cfg = load_config(args.config)
    setup_logging(cfg, args.verbose)
    handler = {
        "run": cmd_run,
        "transcribe": cmd_transcribe,
        "status": cmd_status,
        "retry": cmd_retry,
        "reprocess": cmd_reprocess,
        "resume-gemini": cmd_resume_gemini,
        "resume-claude": cmd_resume_claude,
        "setup": cmd_setup,
        "cron": cmd_cron,
    }[args.command]
    return handler(cfg, args)
