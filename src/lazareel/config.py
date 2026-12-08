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
        "model": None,
    },
    "retries": {
        "max_attempts": 3,
    },
    "schedule": {
        "collect": ["0 8-23 * * *", "0 3 * * *"],
        "transcribe": ["0 2 * * *"],
    },
}


@dataclass(frozen=True)
class LabelSpec:
    name: str
    color: str
    description: str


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
    whisper_model: str
    whisper_compute_type: str
    whisper_threads: int
    vision_max_duration_s: int
    gemini_models: tuple[str, ...]
    max_frames: int
    report_language: str
    report_model: str | None
    max_attempts: int
    schedule_collect: tuple[str, ...]
    schedule_transcribe: tuple[str, ...]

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


def _path(value: str | None) -> Path | None:
    if not value:
        return None
    return Path(os.path.expandvars(value)).expanduser()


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
    labels = {
        name: LabelSpec(name, str(spec.get("color", "ededed")), str(spec.get("description", "")))
        for name, spec in (c["labels"]["items"] or {}).items()
    }
    default_label = c["labels"]["default"]
    if default_label not in labels:
        raise SystemExit(f"config: labels.default '{default_label}' is not in labels.items")

    return Config(
        config_path=path,
        project_dir=path.parent,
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
        whisper_model=c["transcription"]["whisper_model"],
        whisper_compute_type=c["transcription"]["compute_type"],
        whisper_threads=int(c["transcription"]["cpu_threads"]),
        vision_max_duration_s=int(c["vision"]["max_duration_s"]),
        gemini_models=_gemini_models(c["vision"]),
        max_frames=int(c["vision"]["max_frames"]),
        report_language=c["report"]["language"],
        report_model=c["report"]["model"],
        max_attempts=int(c["retries"]["max_attempts"]),
        schedule_collect=tuple(c["schedule"]["collect"] or ()),
        schedule_transcribe=tuple(c["schedule"]["transcribe"] or ()),
    )
