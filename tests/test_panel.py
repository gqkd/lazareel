import http.client
import json
import shutil
import subprocess
import threading
import time
from pathlib import Path
from types import SimpleNamespace

import pytest

from lazareel import cron
from lazareel.config import Categories
from lazareel.cron import BEGIN, END, effective_schedule, replace_block, validate_expr, validate_schedule
from lazareel.panel import Panel, make_server
from lazareel.pipeline import PAUSE_KEY
from lazareel.state import State


# cron expressions


@pytest.mark.parametrize("expr", ["0 8-23 * * *", "0 3 * * *", "*/15 * * * 1-5", "30 2 1,15 * 0", "0  2 * * *"])
def test_valid_expressions(expr):
    assert validate_expr(expr) == " ".join(expr.split())


@pytest.mark.parametrize("expr", [
    "0 8 * *", "0 8 * * * *", "0 24 * * *", "60 1 * * *", "0 2 * * * ; rm -rf ~", "0 2 * * *\n* * * * * evil",
    "0 2 % * *", "@reboot", "0 2 * * 8", "0 0 0 * *", "0 23-8 * * *", "*/0 * * * *", "0 2 * * mon", 5, None,
])
def test_invalid_expressions(expr):
    with pytest.raises(ValueError):
        validate_expr(expr)


def test_validate_schedule():
    assert validate_schedule({"collect": ["0 9 * * *"]}) == {"collect": ["0 9 * * *"], "transcribe": []}
    for bad in ([], {"collect": "0 9 * * *"}, {"collect": ["0 9 * * *"] * 25}):
        with pytest.raises(ValueError):
            validate_schedule(bad)


def test_replace_block_keeps_other_lines_and_old_headers():
    old = "MAILTO=\"\"\n5 * * * * other job\n# >>> lazareel (managed, edit config.yaml then run: lazareel cron install) >>>\n0 2 * * * x\n# <<< lazareel <<<\n"
    new = replace_block(old, f"{BEGIN}\n0 3 * * * y\n{END}")
    assert new.count("lazareel <<<") == 1 and "0 2 * * * x" not in new and "5 * * * * other job" in new


class FakeState:
    def __init__(self, value=None):
        self.value = value

    def get_setting(self, key):
        return self.value


def test_effective_schedule_prefers_a_valid_panel_schedule():
    cfg = SimpleNamespace(schedule_collect=("0 8 * * *",), schedule_transcribe=("0 2 * * *",))
    assert effective_schedule(cfg, FakeState()) == ({"collect": ["0 8 * * *"], "transcribe": ["0 2 * * *"]}, "config")
    saved = json.dumps({"collect": ["0 9 * * *"], "transcribe": []})
    assert effective_schedule(cfg, FakeState(saved))[1] == "panel"
    assert effective_schedule(cfg, FakeState('{"collect": ["bad"]}'))[1] == "config"


# server


class FakeProc:
    def __init__(self):
        self.pid = 1234
        self.code = None

    def poll(self):
        return self.code


@pytest.fixture
def server(tmp_path):
    cfg = SimpleNamespace(
        data_dir=tmp_path, db_path=tmp_path / "s.db", logs_dir=tmp_path, report_language="it",
        gemini_models=("model-a",), schedule_collect=("0 8 * * *",), schedule_transcribe=("0 2 * * *",),
        vault_repo="someone/vault", vault_branch="main", vault_dir=tmp_path / "vault", max_attempts=3,
        vision_max_duration_s=300, claude_token_file=Path("/x/reports.token"),
        categories=Categories((("Agenti", "agenti di coding"), ("Design", ""))),
    )
    state = State(cfg.db_path)
    state.add_item(issue=7, issue_url="https://github.com/someone/vault/issues/7", issue_created_at="2026-01-01T00:00:00Z",
                   label="altro", platform="instagram", video_id="abc", canonical_url="c")
    state.add_event("published", "<img src=x onerror=alert(1)> published", 7)
    state.add_item(issue=8, issue_url="https://github.com/someone/vault/issues/8", issue_created_at="2026-01-02T00:00:00Z",
                   label="training", platform="youtube", video_id="long", canonical_url="https://www.youtube.com/watch?v=long")
    for step in ("download", "vision"):
        state.set_step(8, step, "done")
    state.set_step(8, "transcribe", "waiting")
    state.add_item(issue=9, issue_url="javascript:alert(1)", issue_created_at="2026-01-03T00:00:00Z",
                   label="altro", platform="instagram", video_id="x", canonical_url="javascript:alert(1)")
    state.set_step(9, "transcribe", "failed", error="boom", add_attempt=True)
    for _ in range(2):
        state.set_step(9, "transcribe", "failed", error="boom", add_attempt=True)
    state.close()
    item_dir = tmp_path / "items" / "youtube_long"
    item_dir.mkdir(parents=True)
    (item_dir / "download.json").write_text(json.dumps({"duration": 1500, "media": [{}], "author_handle": "someone"}))
    launched, installed = [], []

    def launcher(cfg, name, args, log_path):
        launched.append((name, args))
        log_path.write_text("hello")
        return FakeProc()

    removed = []

    class FakeGitHub:
        def __init__(self, repo):
            pass

        def remove_label(self, issue, label):
            removed.append((issue, label))

    cfg.failed_label = "failed"
    cfg.items_dir = tmp_path / "items"
    cfg.labels = {}
    panel = Panel(cfg, 0, launcher=launcher, install_cron=lambda cfg, state: installed.append(1), github=FakeGitHub)
    httpd = make_server(panel)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    yield SimpleNamespace(panel=panel, port=panel.port, launched=launched, installed=installed, cfg=cfg, removed=removed)
    httpd.shutdown()
    httpd.server_close()


def call(srv, method, path, body=None, token=True, host=None):
    conn = http.client.HTTPConnection("127.0.0.1", srv.port, timeout=5)
    headers = {"Host": host or f"127.0.0.1:{srv.port}"}
    if token:
        headers["X-Lazareel-Token"] = srv.panel.token if token is True else token
    data = None
    if body is not None:
        data = json.dumps(body).encode()
        headers["Content-Type"] = "application/json"
    conn.request(method, path, body=data, headers=headers)
    resp = conn.getresponse()
    payload = resp.read()
    conn.close()
    return resp.status, payload, resp


def test_token_and_host_are_required(server):
    assert call(server, "GET", "/api/state", token=False)[0] == 403
    assert call(server, "GET", "/api/state", token="wrong")[0] == 403
    assert call(server, "GET", "/api/state", host="evil.example:80")[0] == 403
    assert call(server, "GET", "/", token=False, host="evil.example")[0] == 403
    status, body, resp = call(server, "GET", "/", token=False)
    assert status == 200 and b"panel.js" in body and "script-src 'self'" in resp.getheader("Content-Security-Policy")
    assert call(server, "GET", "/api/state", host=f"localhost:{server.port}")[0] == 200


def test_state_and_events_carry_text_as_data(server):
    status, body, _ = call(server, "GET", "/api/state")
    state = json.loads(body)
    items = {i["issue"]: i for i in state["items"]}
    assert status == 200 and [i["issue"] for i in state["items"]] == [9, 8, 7] and state["last_event_id"] == 1
    assert state["claude_account"] == "reports"  # the token file name, never the token
    assert items[8]["can_transcribe"] and not items[7]["can_transcribe"]
    assert not items[9]["can_transcribe"]  # attempts used up: retry first
    assert state["whisper_queue"] == 1 and state["transcribing"] == []
    assert items[8]["steps"]["download"]["duration"] == 1500 and items[8]["steps"]["download"]["author"] == "someone"
    assert items[8]["source_url"] == "https://www.youtube.com/watch?v=long"
    assert items[9]["source_url"] is None and items[9]["issue_url"] is None  # only https links reach the page
    assert items[9]["steps"]["transcribe"] == {"status": "failed", "attempts": 3, "error": "boom", "source": None,
                                               "language": None, "seconds": None}
    assert state["next_runs"]["collect"] and state["next_runs"]["transcribe"]
    status, body, _ = call(server, "GET", "/api/events?after=0")
    assert json.loads(body)[0]["message"].startswith("<img")  # raw text; the page renders it with textContent
    assert call(server, "GET", "/api/events?after=x")[0] == 400


def test_actions_need_post_and_valid_input(server):
    assert call(server, "GET", "/api/action")[0] == 404
    assert call(server, "POST", "/api/action", {"action": "nope"})[0] == 400
    assert call(server, "POST", "/api/action", {"action": "retry", "issue": 99})[0] == 400
    bad = {"action": "schedule", "schedule": {"collect": ["0 2 * * * ; rm -rf ~"]}}
    assert call(server, "POST", "/api/action", bad)[0] == 400 and server.installed == []
    good = {"action": "schedule", "schedule": {"collect": ["0 9 * * *"], "transcribe": ["30 1 * * *"]}}
    status, body, _ = call(server, "POST", "/api/action", good)
    assert status == 200 and server.installed == [1]
    state = json.loads(call(server, "GET", "/api/state")[1])
    assert state["schedule"] == {"collect": ["0 9 * * *"], "transcribe": ["30 1 * * *"]}
    assert state["schedule_source"] == "panel"


def test_transcribe_one_reel_at_a_time(server):
    assert call(server, "POST", "/api/action", {"action": "transcribe"})[0] == 400  # which reel?
    assert call(server, "POST", "/api/action", {"action": "transcribe", "issue": "8"})[0] == 400
    assert call(server, "POST", "/api/action", {"action": "transcribe", "issue": True})[0] == 400
    assert call(server, "POST", "/api/action", {"action": "transcribe", "issue": 7})[0] == 409  # not waiting
    assert call(server, "POST", "/api/action", {"action": "transcribe", "issue": 8})[0] == 202
    assert server.launched == [("transcribe", ["transcribe", "--ignore-pause", "--issue", "8"])]
    assert call(server, "POST", "/api/action", {"action": "transcribe", "issue": 8})[0] == 409  # still running
    job = json.loads(call(server, "GET", "/api/state")[1])["jobs"]["transcribe"]
    assert job["running"] and job["issue"] == 8


def test_a_cron_transcription_blocks_the_panel_one(server):
    State(server.cfg.db_path).set_step(7, "transcribe", "running")
    assert call(server, "POST", "/api/action", {"action": "transcribe", "issue": 8})[0] == 409
    assert json.loads(call(server, "GET", "/api/state")[1])["transcribing"] == [7]
    assert server.launched == []


def test_jobs_start_once_and_pause_is_stored(server):
    assert call(server, "POST", "/api/action", {"action": "collect"})[0] == 202
    assert call(server, "POST", "/api/action", {"action": "collect"})[0] == 409  # still running
    assert server.launched == [("collect", ["run", "--ignore-pause"])]
    assert json.loads(call(server, "GET", "/api/log?job=collect")[1])["log"] == "hello"
    assert call(server, "GET", "/api/log?job=../../etc/passwd")[0] == 400
    assert call(server, "POST", "/api/action", {"action": "pause"})[0] == 200
    assert State(server.cfg.db_path).get_setting(PAUSE_KEY) == "1"
    assert json.loads(call(server, "GET", "/api/state")[1])["paused"] is True


def test_a_failing_action_answers_with_its_error(server):
    def broken(*args):
        raise OSError("disk full")

    server.panel.launcher = broken
    status, body, _ = call(server, "POST", "/api/action", {"action": "collect"})
    assert status == 500 and "disk full" in json.loads(body)["error"]


def test_report_is_read_from_the_local_vault(server):
    state = State(server.cfg.db_path)
    state.update_item(7, folder="2026/01/a_reel")
    state.update_item(8, folder="../../outside")
    folder = server.cfg.vault_dir / "2026/01/a_reel"
    folder.mkdir(parents=True)
    (folder / "report.md").write_text("# Title\n\n<script>alert(1)</script> text")
    (server.cfg.vault_dir.parent / "outside").mkdir(exist_ok=True)
    (server.cfg.vault_dir.parent / "outside" / "report.md").write_text("secret")
    status, body, _ = call(server, "GET", "/api/report?issue=7")
    data = json.loads(body)
    assert status == 200 and data["markdown"].startswith("# Title") and "<script>" in data["markdown"]  # as text
    assert data["github_url"] == "https://github.com/someone/vault/blob/main/2026/01/a_reel/report.md"
    assert call(server, "GET", "/api/report?issue=8")[0] == 404  # never outside the vault clone
    assert call(server, "GET", "/api/report?issue=9")[0] == 404  # no report yet
    assert call(server, "GET", "/api/report?issue=x")[0] == 400
    assert call(server, "GET", "/api/report?issue=7", token=False)[0] == 403


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="needs ffmpeg")
def test_cover_is_a_frame_of_the_local_video(server):
    item_dir = server.cfg.items_dir / "instagram_abc"
    (item_dir / "media").mkdir(parents=True)
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=c=red:s=64x112:d=2", "-pix_fmt", "yuv420p",
                    str(item_dir / "media" / "abc.mp4")], check=True)
    (item_dir / "download.json").write_text(json.dumps({"media": [{"file": "media/abc.mp4", "duration": 2}]}))
    status, body, resp = call(server, "GET", "/api/cover?issue=7")
    assert status == 200 and resp.getheader("Content-Type") == "image/jpeg" and body[:2] == b"\xff\xd8"
    assert (item_dir / "cover.jpg").is_file()
    assert call(server, "GET", "/api/cover?issue=7")[1] == body  # made once, then read from disk
    long_dir = server.cfg.items_dir / "youtube_long"
    assert call(server, "GET", "/api/cover?issue=8")[0] == 204  # downloaded, but no video file named
    (long_dir / "download.json").write_text(json.dumps({"media": [{"file": "../instagram_abc/media/abc.mp4"}]}))
    assert call(server, "GET", "/api/cover?issue=8")[0] == 204  # never a file outside the item's folder
    assert not (long_dir / "cover.jpg").exists()
    assert call(server, "GET", "/api/cover?issue=9")[0] == 204  # not downloaded
    assert call(server, "GET", "/api/cover?issue=x")[0] == 400
    assert call(server, "GET", "/api/cover?issue=7", token=False)[0] == 403


def test_fonts_are_served_and_the_csp_allows_only_what_the_page_needs(server):
    status, body, resp = call(server, "GET", "/fonts/mona-sans-latin.woff2", token=False)
    assert status == 200 and resp.getheader("Content-Type") == "font/woff2" and body[:4] == b"wOF2"
    assert call(server, "GET", "/fonts/../panel.py", token=False)[0] == 404
    assert call(server, "GET", "/fonts/missing.woff2", token=False)[0] == 404
    assert call(server, "GET", "/fonts/mona-sans-latin.woff2", token=False, host="evil.example")[0] == 403
    csp = call(server, "GET", "/", token=False)[2].getheader("Content-Security-Policy")
    assert "img-src 'self' blob:" in csp and "font-src 'self'" in csp and "script-src 'self'" in csp
    assert "unsafe" not in csp


def test_body_limits(server):
    conn = http.client.HTTPConnection("127.0.0.1", server.port, timeout=5)
    conn.request("POST", "/api/action", body=b"x" * 20000,
                 headers={"Host": f"127.0.0.1:{server.port}", "X-Lazareel-Token": server.panel.token})
    assert conn.getresponse().status == 400
    conn.close()
    assert call(server, "POST", "/api/action", ["not", "an", "object"])[0] == 400


def test_retry_rearms_and_drops_the_failed_label(server):
    state = State(server.cfg.db_path)
    state.update_item(7, status="failed")
    state.set_step(7, "download", "failed", error="boom", add_attempt=True)
    assert call(server, "POST", "/api/action", {"action": "retry", "issue": 7})[0] == 200
    assert State(server.cfg.db_path).get_item(7).status == "active"
    assert State(server.cfg.db_path).get_step(7, "download").status == "pending"
    assert server.removed == [(7, "failed")]


def test_category_change_is_saved_and_published_once(server):
    state = State(server.cfg.db_path)
    state.update_item(7, status="done", category="Design")
    state.close()
    data = json.loads(call(server, "GET", "/api/state")[1])
    assert data["categories"]["names"] == ["Agenti", "Design", "Da smistare"]
    items = {i["issue"]: i for i in data["items"]}
    assert items[7]["category"] == "Design" and not items[7]["category_manual"]
    assert items[8]["category"] == "Da smistare"
    server.panel.sync_delay = 0.2
    bad = [{"issue": 7, "category": "Nope"}, {"issue": 8, "category": "Agenti"}, {"issue": "7", "category": "Agenti"},
           {"issue": 99, "category": "Agenti"}]
    for body in bad:  # unknown category, report not done, not a number, unknown reel
        assert call(server, "POST", "/api/action", {"action": "set_category", **body})[0] == 400
    for name in ("Agenti", "Da smistare"):  # two changes in a row: one publication
        assert call(server, "POST", "/api/action", {"action": "set_category", "issue": 7, "category": name})[0] == 200
    item = {i["issue"]: i for i in json.loads(call(server, "GET", "/api/state")[1])["items"]}[7]
    assert item["category"] == "Da smistare" and item["category_manual"]
    deadline = time.time() + 3
    while not server.launched and time.time() < deadline:
        time.sleep(0.05)
    time.sleep(0.3)
    assert server.launched == [("sync", ["sync-vault"])]
