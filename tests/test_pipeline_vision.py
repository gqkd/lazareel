import json
import time
from types import SimpleNamespace

import pytest

import lazareel.pipeline as pipeline_mod
from lazareel.pipeline import GEMINI_PAUSE_KEY, Pipeline, gemini_pauses, gemini_paused_until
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
        vision_max_duration_s=300, gemini_models=("model-a", "model-b"), max_frames=6, failed_label="failed",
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


def test_transient_error_counts_one_attempt_per_run(tmp_path, monkeypatch):
    pipe, state, gh = make(tmp_path)
    monkeypatch.setattr(pipeline_mod, "analyze", lambda *a, **k: (_ for _ in ()).throw(VisionError("503", transient=True)))
    pipe.advance(state.get_item(1))
    step = state.get_step(1, "vision")
    assert step.status == "failed" and step.attempts == 1


def test_quota_on_every_model_waits_without_attempts(tmp_path, monkeypatch):
    pipe, state, gh = make(tmp_path)
    calls = []

    def quota(videos, caption, cfg, models, on_quota):
        calls.append(list(models))
        for model in models:
            on_quota(model, 3600)
        raise VisionError("quota everywhere", transient=True, retry_after=3600)

    monkeypatch.setattr(pipeline_mod, "analyze", quota)
    pipe.advance(state.get_item(1))
    pipe.advance(state.get_item(1))
    assert calls == [["model-a", "model-b"]]  # second run: every model paused, Gemini not called
    step = state.get_step(1, "vision")
    assert step.status == "waiting" and step.attempts == 0
    assert gemini_paused_until(state, "model-a") > time.time()
    assert gemini_paused_until(state, "model-b") > time.time()
    assert [e["kind"] for e in state.recent_events()].count("vision_quota") == 2
    state.set_setting(GEMINI_PAUSE_KEY, "{}")
    assert gemini_pauses(state) == {}


def _ok_analysis(models_seen):
    def fake(videos, caption, cfg, models, on_quota):
        models_seen.append(list(models))
        analysis = {"summary": "s", "spoken_language": "", "transcript": [], "on_screen": [], "entities": [],
                    "key_frames": []}
        return analysis, {"model": models[0], "total_tokens": 1}
    return fake


def test_paused_model_is_skipped(tmp_path, monkeypatch):
    pipe, state, gh = make(tmp_path)
    seen = []
    monkeypatch.setattr(pipeline_mod, "analyze", _ok_analysis(seen))
    pipe.pause_model("model-a", 3600)
    assert pipe._step_vision(state.get_item(1)) == "done"
    assert seen == [["model-b"]]
    saved = json.loads((tmp_path / "items" / state.get_item(1).key / "analysis.json").read_text())
    assert saved["usage"]["model"] == "model-b"


def test_pause_of_one_model_survives_a_pause_of_another(tmp_path):
    pipe, state, gh = make(tmp_path)
    pipe.pause_model("model-a", 3600)
    pipe.pause_model("model-b", 7200)
    assert set(gemini_pauses(state)) == {"model-a", "model-b"}


def test_pause_written_before_the_chain_is_still_read(tmp_path, monkeypatch):
    pipe, state, gh = make(tmp_path)
    state.set_setting(GEMINI_PAUSE_KEY, json.dumps({"model": "model-a", "until": time.time() + 3600}))
    assert gemini_paused_until(state, "model-a") > time.time()
    assert gemini_paused_until(state, "model-b") == 0
    seen = []
    monkeypatch.setattr(pipeline_mod, "analyze", _ok_analysis(seen))
    assert pipe._step_vision(state.get_item(1)) == "done"
    assert seen == [["model-b"]]


def test_expired_pause_is_dropped(tmp_path):
    pipe, state, gh = make(tmp_path)
    state.set_setting(GEMINI_PAUSE_KEY, json.dumps({"model-a": time.time() - 1, "model-b": "garbage"}))
    assert gemini_pauses(state) == {}


def test_label_from_github_then_from_the_body_then_default(tmp_path):
    pipe, state, gh = make(tmp_path)
    pipe.cfg.labels = {"training": 1, "altro": 1}
    pipe.cfg.default_label = "altro"
    assert pipe.pick_label({"labels": [{"name": "training"}], "body": "label: altro"}) == "training"
    assert pipe.pick_label({"labels": [], "body": "https://x\n\nlabel: Training\n"}) == "training"
    assert pipe.pick_label({"labels": [{"name": "unknown"}], "body": "label: nope"}) == "altro"
    assert pipe.pick_label({"labels": [], "body": None}) == "altro"


def test_transcribe_only_the_issues_asked_for(tmp_path, monkeypatch):
    pipe, state, gh = make(tmp_path)
    state.add_item(issue=2, issue_url="u", issue_created_at="2026-01-01T00:00:00Z", label="altro",
                   platform="instagram", video_id="def", canonical_url="c")
    (pipe.cfg.items_dir / "instagram_def").mkdir()
    (pipe.cfg.items_dir / "instagram_def" / "download.json").write_text(json.dumps({"duration": 30.0, "media": []}))
    for issue in (1, 2):
        state.set_step(issue, "transcribe", "waiting")
    monkeypatch.setattr(Pipeline, "open_issues", lambda self, raw=None: [{"number": 1}, {"number": 2}])
    done = []

    class FakeWhisper:
        def __init__(self, *args):
            pass

        def transcribe_item(self, item_dir, dl, lang):
            done.append(item_dir.name)

    monkeypatch.setattr(pipeline_mod, "Whisper", FakeWhisper)
    pipe.cfg.whisper_model, pipe.cfg.whisper_compute_type, pipe.cfg.whisper_threads = "small", "int8", 1
    assert pipe.transcribe({2}) == 1
    assert done == ["instagram_def"]
    assert state.get_step(1, "transcribe").status == "waiting" and state.get_step(2, "transcribe").status == "done"
    assert pipe.transcribe({99}) == 0


def test_issues_closed_by_hand_are_archived(tmp_path):
    pipe, state, gh = make(tmp_path)
    for issue, status in ((2, "failed"), (3, "unsupported"), (4, "done"), (5, "failed")):
        state.add_item(issue=issue, issue_url="u", issue_created_at="2026-01-01T00:00:00Z", label="altro", status=status)
    pipe.forget_closed({5}, complete=True)
    status = {i.issue: i.status for i in state.items()}
    assert status == {1: "closed", 2: "closed", 3: "closed", 4: "done", 5: "failed"}
    state.update_item(2, status="failed")
    pipe.forget_closed(set(), complete=False)  # a truncated list of open issues proves nothing
    assert state.get_item(2).status == "failed"


def test_a_reopened_issue_is_taken_up_again(tmp_path):
    pipe, state, gh = make(tmp_path)
    pipe.cfg.labels, pipe.cfg.default_label = {"altro": None}, "altro"
    state.set_step(1, "vision", "failed", error="boom", add_attempt=True)
    state.update_item(1, status="closed")
    issue = {"number": 1, "title": "", "body": "https://www.instagram.com/reel/abc/", "labels": [],
             "url": "u", "createdAt": "2026-01-01T00:00:00Z"}
    item = pipe.ingest(issue)
    assert item.status == "active" and state.get_step(1, "vision").status == "pending"
    assert state.get_step(1, "download").status == "done"  # finished steps are kept
    # an issue that had no usable link is read again from its (edited) text
    state.add_item(issue=2, issue_url="u", issue_created_at="2026-01-01T00:00:00Z", label="altro", status="closed")
    item = pipe.ingest({**issue, "number": 2, "body": "now with a link https://www.instagram.com/reel/DgTestReel1/"})
    assert item.status == "active" and item.video_id == "DgTestReel1"


def test_retry_rereads_an_item_without_a_video(tmp_path):
    pipe, state, gh = make(tmp_path)
    gh.remove_label = lambda number, label: None
    state.add_item(issue=2, issue_url="u", issue_created_at="2026-01-01T00:00:00Z", label="altro", status="closed")
    assert pipe.retry(2) and state.get_item(2) is None
