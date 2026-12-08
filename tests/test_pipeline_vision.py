import json
import time
from types import SimpleNamespace

import pytest

import lazareel.pipeline as pipeline_mod
from lazareel.pipeline import GEMINI_PAUSE_KEY, Pipeline, gemini_paused_until
from lazareel.state import State
from lazareel.vision import VisionError


class FakeGitHub:
    def __init__(self):
        self.comments, self.labels = [], []

    def comment(self, number, body):
        self.comments.append((number, body))

    def add_label(self, number, label):
        self.labels.append((number, label))


def make(tmp_path, has_audio=True):
    cfg = SimpleNamespace(
        items_dir=tmp_path / "items", vault_dir=tmp_path / "vault", max_attempts=3, report_language="it",
        vision_max_duration_s=300, gemini_model="model-a", max_frames=6, failed_label="failed",
    )
    state = State(tmp_path / "s.db")
    item = state.add_item(issue=1, issue_url="u", issue_created_at="2026-01-01T00:00:00Z", label="altro",
                          platform="instagram", video_id="abc", canonical_url="c")
    item_dir = cfg.items_dir / item.key
    item_dir.mkdir(parents=True)
    dl = {"duration": 60.0, "is_carousel": False, "subtitles": None, "caption": "",
          "media": [{"index": 0, "file": "media/abc.mp4", "duration": 60.0, "has_audio": has_audio}]}
    (item_dir / "download.json").write_text(json.dumps(dl))
    state.set_step(1, "download", "done")
    gh = FakeGitHub()
    return Pipeline(cfg, state, gh), state, gh


def test_transient_errors_fall_back_to_whisper(tmp_path, monkeypatch):
    pipe, state, gh = make(tmp_path)
    monkeypatch.setattr(pipeline_mod, "analyze", lambda *a, **k: (_ for _ in ()).throw(VisionError("503", transient=True)))
    for _ in range(3):
        pipe.advance(state.get_item(1))
    assert state.get_step(1, "vision").status == "skipped"
    assert state.get_step(1, "transcribe").status == "waiting"
    assert state.get_item(1).status == "active"
    assert gh.comments == []
    kinds = [e["kind"] for e in state.recent_events()]
    assert "vision_skipped" in kinds and "queued" in kinds


def test_permanent_error_fails_normally(tmp_path, monkeypatch):
    pipe, state, gh = make(tmp_path)
    monkeypatch.setattr(pipeline_mod, "analyze", lambda *a, **k: (_ for _ in ()).throw(VisionError("bad key")))
    for _ in range(3):
        pipe.advance(state.get_item(1))
    assert state.get_item(1).status == "failed"
    assert state.get_step(1, "transcribe").status == "pending"
    assert len(gh.comments) == 1 and gh.labels == [(1, "failed")]


@pytest.mark.parametrize("has_audio", [False])
def test_transient_error_on_silent_video_does_not_publish_empty(tmp_path, monkeypatch, has_audio):
    pipe, state, gh = make(tmp_path, has_audio=has_audio)
    monkeypatch.setattr(pipeline_mod, "analyze", lambda *a, **k: (_ for _ in ()).throw(VisionError("503", transient=True)))
    for _ in range(3):
        pipe.advance(state.get_item(1))
    assert state.get_item(1).status == "failed"


def test_quota_pause_waits_without_attempts_and_is_per_model(tmp_path, monkeypatch):
    pipe, state, gh = make(tmp_path)
    calls = []

    def quota(*a, **k):
        calls.append(1)
        raise VisionError("quota", transient=True, retry_after=3600)

    monkeypatch.setattr(pipeline_mod, "analyze", quota)
    pipe.advance(state.get_item(1))
    pipe.advance(state.get_item(1))
    assert len(calls) == 1  # second run does not call Gemini
    step = state.get_step(1, "vision")
    assert step.status == "waiting" and step.attempts == 0
    assert gemini_paused_until(state, "model-a") > time.time()
    assert gemini_paused_until(state, "model-b") == 0
    state.set_setting(GEMINI_PAUSE_KEY, "{}")
    assert gemini_paused_until(state, "model-a") == 0
