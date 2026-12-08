from lazareel.publish import cell, folder_for, render_index, safe_part
from lazareel.state import State


def test_safe_part_blocks_traversal_and_odd_chars():
    assert safe_part("../../etc/passwd") == "etc-passwd"
    assert safe_part(".hidden") == "hidden"
    assert safe_part("Some & Name 🛸") == "Some-Name"
    assert safe_part("a" * 100) == "a" * 40
    assert safe_part(None) == ""


def test_folder_for_uses_issue_date_and_whitelist():
    folder = folder_for("2026-03-04T10:00:00Z", "some.user", "Ab_c-1")
    assert folder == "2026/03/2026-03-04_some.user_Ab_c-1"
    assert folder_for("2026-03-04T10:00:00Z", "", "x").endswith("_unknown_x")


def test_cell_escapes_markdown():
    assert cell("a | b\nc") == "a \\| b c"
    assert cell("[x](http://evil)") == "\\[x\\](http://evil)"
    assert cell("<script>") == "&lt;script&gt;"
    assert cell("x" * 200).endswith("…")


def test_render_index_sorted_and_escaped():
    metas = [
        ("2026/01/old", {"shared_at": "2026-01-01T00:00:00Z", "label": "altro", "title": "old", "report": {}}),
        ("2026/02/new", {"shared_at": "2026-02-01T00:00:00Z", "label": "training", "title": "a|b", "report": {"verdict": "ok"}}),
    ]
    out = render_index(metas, "it")
    rows = [ln for ln in out.splitlines() if ln.startswith("| 2026")]
    assert rows[0].startswith("| 2026-02-01 | training | a\\|b | ok |")
    assert "(2026/01/old/report.md)" in rows[1]


def test_state_steps_and_retry(tmp_path):
    st = State(tmp_path / "s.db")
    st.add_item(issue=1, issue_url="u", issue_created_at="2026-01-01T00:00:00Z", label="altro",
                platform="youtube", video_id="v", canonical_url="c")
    s = st.set_step(1, "download", "failed", error="boom", add_attempt=True)
    s = st.set_step(1, "download", "failed", error="boom", add_attempt=True)
    assert s.attempts == 2 and s.last_error == "boom"
    st.set_step(1, "transcribe", "running")
    assert st.reset_running(["transcribe"], "waiting") == 1
    assert st.get_step(1, "transcribe").status == "waiting"
    st.update_item(1, status="failed", failure_commented=1)
    st.reset_for_retry(1)
    item = st.get_item(1)
    assert item.status == "active" and not item.failure_commented
    d = st.get_step(1, "download")
    assert d.status == "pending" and d.attempts == 0
    assert st.get_step(1, "transcribe").status == "waiting"  # untouched by retry


def test_events_and_reset_steps(tmp_path):
    st = State(tmp_path / "s.db")
    st.add_item(issue=2, issue_url="u", issue_created_at="2026-01-01T00:00:00Z", label="altro",
                platform="youtube", video_id="v", canonical_url="c")
    assert st.get_item(2).runs == 1
    for step in ("download", "transcribe", "report", "publish"):
        st.set_step(2, step, "done", data={"run": 1})
    st.reset_steps(2, ["report", "publish"])
    assert st.get_step(2, "report").data == {}
    assert st.get_step(2, "transcribe").data == {"run": 1}
    assert st.get_step(2, "transcribe").status == "done"
    assert st.get_step(2, "report").status == "pending"
    st.add_event("published", "Issue #2: report pubblicato", 2)
    st.add_event("queued", "Issue #3: in coda", 3)
    events = st.recent_events(limit=5)
    assert [e["kind"] for e in events] == ["queued", "published"]
    assert [e["kind"] for e in st.recent_events(after_id=events[0]["id"])] == []


def test_report_marker_per_run():
    from lazareel.publish import MARK_REPORT, report_marker

    assert report_marker(1) == MARK_REPORT
    assert report_marker(2) != report_marker(3)
