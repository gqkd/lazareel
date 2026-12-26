"""Configuration: config.yaml merged over defaults, secrets from .env."""

from __future__ import annotations

import copy
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv

DEFAULTS: dict[str, Any] = {
    "paths": {
        "data_dir": "~/lazareel-data",
        "vault_dir": None,  # defaults to <data_dir>/vault
    },
    "vault": {
        "repo": None,  # owner/name, required
        "branch": "main",
        "allowed_authors": [],  # empty: only the repo owner
    },
    "labels": {
        "default": "altro",
        "failed": "failed",
        "items": {
            "training": {"color": "1d76db", "description": "Learning angle: concepts and resources"},
            "azienda": {"color": "5319e7", "description": "Fit for company products: risks, costs, licenses"},
            "da-provare": {"color": "0e8a16", "description": "Detailed test plan"},
            "altro": {"color": "c5def5", "description": "Base report"},
        },
    },
    "download": {
        "max_short_side": 720,
    },
    "transcription": {
        "whisper_model": "small",
        "compute_type": "int8",
        "cpu_threads": 4,
    },
    "vision": {
        "max_duration_s": 300,
        # tried in order: the next one when a model is out of quota or overloaded (each has its own free quota)
        "gemini_models": ["gemini-3.5-flash-lite", "gemini-3.8-flash", "gemini-4-hydrogen"],
        "max_frames": 6,
    },
    "report": {
        "language": "it",
        "model": None,  # claude model (alias or full name); None: the account default
        "effort": None,  # low, medium, high, xhigh, max; None: the default
        "work_dir": "/tmp/lazareel-work",  # empty cwd of the claude sessions, outside the vault and the data dir
        "timeout_s": 1800,
        "private_terms": [],  # more words a web search or fetch must never contain (email and names are added)
    },
    "retries": {
        "max_attempts": 3,
    },
    "schedule": {
        "collect": ["0 8-23 * * *", "0 3 * * *"],
        "transcribe": [],  # whisper only from the panel (Transcribe on each reel); e.g. ["0 2 * * *"] for nightly
    },
    "panel": {
        "port": 8642,  # lazareel serve listens on 127.0.0.1:<port>
    },
    "categories": {
        "default": None,  # where a reel goes when no category fits; None: "Da smistare" (it), "To sort" (en)
        "items": {},  # name -> one line on what goes there; empty: no categories
    },
}

DEFAULT_CATEGORY = {"it": "Da smistare", "en": "To sort"}
MAX_CATEGORY_NAME = 40
MAX_CATEGORY_DESCRIPTION = 300


@dataclass(frozen=True)
class LabelSpec:
    name: str
    color: str
    description: str
    overlay: Path | None = None  # extra report instructions for this label; missing file: base report
    model: str | None = None  # claude model for this label's reports (None: report.model)


@dataclass(frozen=True)
class Categories:
    """The user's categories: tabs of the panel and sections of INDEX.md. Claude picks one for each report, the
    user can change it. No items: the feature is off."""
    items: tuple[tuple[str, str], ...] = ()  # (name, description) in the order of config.yaml
    default: str = DEFAULT_CATEGORY["it"]

    @property
    def enabled(self) -> bool:
        return bool(self.items)

    @property
    def names(self) -> tuple[str, ...]:
        """Every category a reel can be in, in order; the default one last unless it is listed."""
        names = tuple(name for name, _ in self.items)
        return names if self.default in names else (*names, self.default)

    def resolve(self, name: str | None) -> str | None:
        """The category to show: a removed or unknown one becomes the default; None when the feature is off."""
        if not self.enabled:
            return None
        return name if name in self.names else self.default


@dataclass(frozen=True)
class Config:
    config_path: Path
    project_dir: Path
    data_dir: Path
    vault_dir: Path
    vault_repo: str
    vault_branch: str
    allowed_authors: tuple[str, ...]
    labels: dict[str, LabelSpec]
    default_label: str
    failed_label: str
    max_short_side: int
    cookies_file: Path | None
    claude_token_file: Path | None  # LAZAREEL_CLAUDE_TOKEN_FILE: the account the reports use
    whisper_model: str
    whisper_compute_type: str
    whisper_threads: int
    vision_max_duration_s: int
    gemini_models: tuple[str, ...]
    max_frames: int
    report_language: str
    report_model: str | None
    report_effort: str | None
    report_work_dir: Path
    report_timeout_s: int
    report_private_terms: tuple[str, ...]
    max_attempts: int
    schedule_collect: tuple[str, ...]
    schedule_transcribe: tuple[str, ...]
    panel_port: int = 8642
    categories: Categories = Categories()

    @property
    def items_dir(self) -> Path:
        return self.data_dir / "items"

    @property
    def logs_dir(self) -> Path:
        return self.data_dir / "logs"

    @property
    def db_path(self) -> Path:
        return self.data_dir / "state.db"

    @property
    def locks_dir(self) -> Path:
        return self.data_dir / "locks"

    @property
    def vault_owner(self) -> str:
        return self.vault_repo.split("/", 1)[0]


def _merge(base: dict, override: dict) -> dict:
    out = copy.deepcopy(base)
    for key, value in (override or {}).items():
        if isinstance(value, dict) and isinstance(out.get(key), dict) and key != "items":
            out[key] = _merge(out[key], value)
        else:
            out[key] = value
    return out


def _gemini_models(vision: dict) -> tuple[str, ...]:
    """vision.gemini_models (list); a config that still has the old single vision.gemini_model keeps working."""
    if "gemini_model" in vision and vision["gemini_models"] == DEFAULTS["vision"]["gemini_models"]:
        models = [vision["gemini_model"]]
    else:
        models = vision["gemini_models"]
    if isinstance(models, str):
        models = [models]
    models = tuple(str(m).strip() for m in models or () if str(m).strip())
    if not models:
        raise SystemExit("config: vision.gemini_models must list at least one model")
    return models


def _path(value: str | None, base: Path | None = None) -> Path | None:
    """~ and $VARS expanded; a relative path is taken from base when given."""
    if not value:
        return None
    path = Path(os.path.expandvars(str(value))).expanduser()
    return base / path if base and not path.is_absolute() else path


def _port(value: Any) -> int:
    try:
        port = int(value)
    except (TypeError, ValueError):
        port = 0
    if not 1024 <= port <= 65535:
        raise SystemExit(f"config: panel.port must be a number from 1024 to 65535, not {value!r}")
    return port


def _category_name(value: Any, what: str) -> str:
    name = " ".join(str(value or "").split())
    if not name or len(name) > MAX_CATEGORY_NAME:
        raise SystemExit(f"config: {what} must be a name of 1 to {MAX_CATEGORY_NAME} characters, not {value!r}")
    return name


def _categories(c: dict, lang: str) -> Categories:
    """categories.items as a mapping (name: description) or a plain list of names."""
    raw = c.get("items") or {}
    pairs = raw.items() if isinstance(raw, dict) else ((name, "") for name in raw)
    items: list[tuple[str, str]] = []
    for name, description in pairs:
        name = _category_name(name, "a category")
        if name.lower() in {n.lower() for n, _ in items}:
            raise SystemExit(f"config: the category {name!r} is listed twice")
        description = " ".join(str(description or "").split())
        if len(description) > MAX_CATEGORY_DESCRIPTION:
            raise SystemExit(f"config: the description of {name!r} is longer than {MAX_CATEGORY_DESCRIPTION} characters")
        items.append((name, description))
    default = c.get("default")
    default = _category_name(default, "categories.default") if default else DEFAULT_CATEGORY.get(lang, "To sort")
    for name, _ in items:  # the default may be listed with a description: use its spelling
        if name.lower() == default.lower():
            default = name
    return Categories(tuple(items), default)


def default_config_path() -> Path:
    env = os.environ.get("LAZAREEL_CONFIG")
    return Path(env).expanduser() if env else Path.cwd() / "config.yaml"


def load_config(path: Path | None = None) -> Config:
    path = (path or default_config_path()).resolve()
    if not path.exists():
        raise SystemExit(f"config not found: {path} (copy config.example.yaml to config.yaml)")
    load_dotenv(path.parent / ".env")
    raw = yaml.safe_load(path.read_text()) or {}
    c = _merge(DEFAULTS, raw)

    if not c["vault"]["repo"] or "/" not in c["vault"]["repo"]:
        raise SystemExit("config: vault.repo must be 'owner/name'")

    data_dir = _path(c["paths"]["data_dir"])
    vault_dir = _path(c["paths"]["vault_dir"]) or data_dir / "vault"
    project_dir = path.parent
    labels = {}
    for name, spec in (c["labels"]["items"] or {}).items():
        spec = spec or {}
        overlay = spec.get("overlay") or f"prompts/labels/{name}.md"
        labels[name] = LabelSpec(
            name, str(spec.get("color", "ededed")), str(spec.get("description", "")),
            _path(overlay, base=project_dir), str(spec["model"]).strip() if spec.get("model") else None,
        )
    default_label = c["labels"]["default"]
    if default_label not in labels:
        raise SystemExit(f"config: labels.default '{default_label}' is not in labels.items")

    return Config(
        config_path=path,
        project_dir=project_dir,
        data_dir=data_dir,
        vault_dir=vault_dir,
        vault_repo=c["vault"]["repo"],
        vault_branch=c["vault"]["branch"],
        allowed_authors=tuple(c["vault"]["allowed_authors"] or ()),
        labels=labels,
        default_label=default_label,
        failed_label=c["labels"]["failed"],
        max_short_side=int(c["download"]["max_short_side"]),
        cookies_file=_path(os.environ.get("LAZAREEL_COOKIES_FILE")),
        claude_token_file=_path(os.environ.get("LAZAREEL_CLAUDE_TOKEN_FILE")),
        whisper_model=c["transcription"]["whisper_model"],
        whisper_compute_type=c["transcription"]["compute_type"],
        whisper_threads=int(c["transcription"]["cpu_threads"]),
        vision_max_duration_s=int(c["vision"]["max_duration_s"]),
        gemini_models=_gemini_models(c["vision"]),
        max_frames=int(c["vision"]["max_frames"]),
        report_language=c["report"]["language"],
        report_model=c["report"]["model"],
        report_effort=c["report"]["effort"],
        report_work_dir=_path(c["report"]["work_dir"]) or Path("/tmp/lazareel-work"),
        report_timeout_s=int(c["report"]["timeout_s"]),
        report_private_terms=tuple(str(x) for x in c["report"]["private_terms"] or ()),
        max_attempts=int(c["retries"]["max_attempts"]),
        schedule_collect=tuple(c["schedule"]["collect"] or ()),
        schedule_transcribe=tuple(c["schedule"]["transcribe"] or ()),
        panel_port=_port(c["panel"]["port"]),
        categories=_categories(c["categories"] or {}, c["report"]["language"]),
    )
