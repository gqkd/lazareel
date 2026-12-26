"""lazareel command line."""

from __future__ import annotations

import argparse
import json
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
from .download import ytdlp_version
from .pipeline import (
    CLAUDE_PAUSE_KEY, GEMINI_PAUSE_KEY, PAUSE_KEY, STEPS, Pipeline, claude_paused_until, gemini_pauses,
)
from .report import ReportError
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


def paused(cfg: Config) -> bool:
    return State(cfg.db_path).get_setting(PAUSE_KEY) == "1"


def run_collect(cfg: Config, ignore_pause: bool = False) -> int:
    if not ignore_pause and paused(cfg):
        log.info("paused (lazareel resume or the panel turns it back on), skipping collect")
        return 0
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
    return run_collect(cfg, ignore_pause=args.ignore_pause)


def cmd_transcribe(cfg: Config, args: argparse.Namespace) -> int:
    if not args.ignore_pause and paused(cfg):
        log.info("paused (lazareel resume or the panel turns it back on), skipping transcription")
        return 0
    with try_lock(cfg.locks_dir / "transcribe.lock") as acquired:
        if not acquired:
            log.info("transcription already running, skipping")
            return 0
        os.nice(19)
        done = make_pipeline(cfg).transcribe(set(args.issue) if args.issue else None)
    if done:
        run_collect(cfg, ignore_pause=True)  # finish light steps for what was just transcribed (skips if busy)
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
    schedule, source = cron.effective_schedule(cfg, state)
    print(f"\nwhisper queue: {waiting} item(s); scheduled at: {', '.join(schedule['transcribe']) or 'never'}")
    pauses = gemini_pauses(state)
    chain = " > ".join(f"{m} (paused until {time.strftime('%Y-%m-%d %H:%M', time.localtime(pauses[m]))})"
                       if m in pauses else m for m in cfg.gemini_models)
    print(f"Gemini models, in order: {chain}")
    if state.get_setting(PAUSE_KEY) == "1":
        print("PAUSED: cron runs are skipped (lazareel resume, or the panel, turns them back on)")
    print(f"schedule ({source}): collect {', '.join(schedule['collect']) or 'never'}; "
          f"transcribe {', '.join(schedule['transcribe']) or 'never'}")
    version, age = ytdlp_version()
    old = f" (released {age} days ago: consider updating it, see README)" if age is not None and age > 30 else ""
    print(f"yt-dlp {version}{old}")
    account = f"the token in {cfg.claude_token_file}" if cfg.claude_token_file else "the claude login"
    print(f"Claude account for reports: {account}")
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
    if not make_pipeline(cfg).retry(args.issue):
        print(f"issue #{args.issue} is not known yet")
        return 1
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
        return run_collect(cfg, ignore_pause=True)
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
    state = State(cfg.db_path)
    schedule, source = cron.effective_schedule(cfg, state)
    block = cron.build_block(cfg, schedule)
    if args.action == "install":
        cron.install(cfg, state)
        print("crontab updated:")
    print(f"# schedule from: {source}\n{block}")
    return 0


def cmd_pause(cfg: Config, args: argparse.Namespace) -> int:
    State(cfg.db_path).set_setting(PAUSE_KEY, "1")
    print("paused: cron runs are skipped until lazareel resume (manual commands with --ignore-pause still work)")
    return 0


def cmd_resume(cfg: Config, args: argparse.Namespace) -> int:
    State(cfg.db_path).set_setting(PAUSE_KEY, "0")
    print("resumed: cron runs work again")
    return 0


def publish_categories(cfg: Config) -> int:
    """Write the categories of the state to the vault, unless a collect run holds it (it does so at its end)."""
    with try_lock(cfg.locks_dir / "collect.lock") as acquired:
        if not acquired:
            print("a collect run holds the vault: it publishes the categories when it ends")
            return 0
        pipeline = make_pipeline(cfg)
        try:
            changed = pipeline.sync_categories()
        except Exception as exc:  # noqa: BLE001  told to the panel as an event
            log.error("categories not published to the vault: %s", exc)
            pipeline.event("categories_failed", error=str(exc)[:200])
            return 1
    print(f"vault up to date: {changed} reel(s) changed")
    return 0


def cmd_sync_vault(cfg: Config, args: argparse.Namespace) -> int:
    return publish_categories(cfg)


def cmd_classify(cfg: Config, args: argparse.Namespace) -> int:
    from .classify import candidates, classify, read_report, signature

    cats = cfg.categories
    if not cats.enabled:
        print("no categories in config.yaml (categories.items): nothing to sort")
        return 1
    state = State(cfg.db_path)
    items = candidates(cfg, state, redo=args.all)
    if not items:
        print("every report already has a category (--all sorts again the ones Claude chose)")
        return 0
    saved_path = cfg.data_dir / "classify_proposal.json"
    sig = signature(cfg, items)
    try:
        saved = json.loads(saved_path.read_text())
    except (OSError, ValueError):
        saved = {}
    if args.apply and saved.get("signature") == sig:
        picks = {int(k): v for k, v in saved["picks"].items() if v in cats.names}
    else:
        print(f"asking Claude to sort {len(items)} report(s)...")
        try:
            picks = classify(cfg, items)
        except ReportError as exc:
            print(f"classification failed: {exc}")
            return 1
        saved_path.write_text(json.dumps({"signature": sig, "picks": picks}, ensure_ascii=False))
    for item in items:
        title = read_report(cfg, item).get("title") or item.video_id or ""
        now = f" (was {item.category})" if item.category else ""
        print(f"#{item.issue:<4} {picks.get(item.issue, '-'):<24} {title[:70]}{now}")
    print()
    for name in cats.names:
        count = sum(1 for v in picks.values() if v == name)
        if count:
            print(f"{count:>4}  {name}")
    missing = [item.issue for item in items if item.issue not in picks]
    if missing:
        print(f"no answer for {len(missing)} report(s): {', '.join(f'#{i}' for i in missing)} (they stay as they are)")
    if not args.apply:
        again = "lazareel classify --all --apply" if args.all else "lazareel classify --apply"
        print(f"\nnothing saved yet: {again} saves these categories without asking Claude again")
        return 0
    for issue, name in picks.items():
        state.update_item(issue, category=name, category_manual=0)
    saved_path.unlink(missing_ok=True)
    print(f"saved {len(picks)} categories")
    return publish_categories(cfg)


def cmd_serve(cfg: Config, args: argparse.Namespace) -> int:
    from .panel import serve

    return serve(cfg, args.port or cfg.panel_port)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="lazareel")
    parser.add_argument("--config", type=Path, help="path to config.yaml (default: $LAZAREEL_CONFIG or ./config.yaml)")
    parser.add_argument("-v", "--verbose", action="store_true")
    sub = parser.add_subparsers(dest="command", required=True)
    p_run = sub.add_parser("run", help="collect: light steps for every open issue")
    p_run.add_argument("--ignore-pause", action="store_true", help="run even if paused")
    p_tr = sub.add_parser("transcribe", help="heavy pass: whisper on the queued items, then collect")
    p_tr.add_argument("--ignore-pause", action="store_true", help="run even if paused")
    p_tr.add_argument("--issue", type=int, action="append", help="only this issue (repeatable)")
    sub.add_parser("pause", help="stop automatic (cron) runs until lazareel resume")
    sub.add_parser("resume", help="let automatic (cron) runs work again")
    p_serve = sub.add_parser("serve", help="local control panel on 127.0.0.1")
    p_serve.add_argument("--port", type=int, help="override panel.port of config.yaml (default 8642)")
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
    p_cl = sub.add_parser("classify", help="sort the done reels into your categories (shows the result; --apply saves)")
    p_cl.add_argument("--all", action="store_true", help="also sort again the reels Claude already sorted (not yours)")
    p_cl.add_argument("--apply", action="store_true", help="save the categories and publish them to the vault")
    sub.add_parser("sync-vault", help="publish the categories to the vault (the panel runs it after a change)")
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
        "pause": cmd_pause,
        "resume": cmd_resume,
        "serve": cmd_serve,
        "classify": cmd_classify,
        "sync-vault": cmd_sync_vault,
    }[args.command]
    return handler(cfg, args)
