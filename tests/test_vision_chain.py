import pytest
from google.genai import errors

import lazareel.vision as vision
from lazareel.vision import VisionError, _generate, run_chain


def attempts(behaviour):
    """attempt(model, last) that raises or answers according to behaviour[model]; records the calls."""
    calls = []

    def attempt(model, last):
        calls.append((model, last))
        outcome = behaviour[model]
        if isinstance(outcome, Exception):
            raise outcome
        return outcome

    return attempt, calls


def test_first_model_answers():
    attempt, calls = attempts({"a": "ok-a", "b": "ok-b"})
    assert run_chain(["a", "b"], attempt) == ("ok-a", [])
    assert calls == [("a", False)]


def test_transient_failure_moves_to_next_model_and_only_last_is_last():
    attempt, calls = attempts({"a": VisionError("503", transient=True, next_model=True), "b": "ok-b"})
    result, skipped = run_chain(["a", "b"], attempt)
    assert result == "ok-b" and [m for m, _ in skipped] == ["a"]
    assert calls == [("a", False), ("b", True)]


def test_quota_hit_is_reported_even_when_next_model_answers():
    quota = []
    attempt, _ = attempts({"a": VisionError("q", transient=True, retry_after=3600, next_model=True), "b": "ok-b"})
    result, _ = run_chain(["a", "b"], attempt, on_quota=lambda m, s: quota.append((m, s)))
    assert result == "ok-b" and quota == [("a", 3600)]


def test_quota_on_every_model_raises_with_the_earliest_reset():
    quota = []
    attempt, _ = attempts({
        "a": VisionError("q", transient=True, retry_after=3600, next_model=True),
        "b": VisionError("q", transient=True, retry_after=600, next_model=True),
    })
    with pytest.raises(VisionError) as exc:
        run_chain(["a", "b"], attempt, on_quota=lambda m, s: quota.append(m))
    assert exc.value.retry_after == 600 and exc.value.transient
    assert quota == ["a", "b"]


def test_every_model_overloaded_is_one_transient_error():
    attempt, calls = attempts({
        "a": VisionError("503", transient=True, next_model=True),
        "b": VisionError("q", transient=True, retry_after=3600, next_model=True),
    })
    with pytest.raises(VisionError) as exc:
        run_chain(["a", "b"], attempt)
    assert exc.value.transient and not exc.value.retry_after
    assert len(calls) == 2


@pytest.mark.parametrize("error", [
    VisionError("network error", transient=True),  # network, timeout: another model would not help
    VisionError("bad key"),  # permanent
])
def test_errors_that_do_not_belong_to_the_model_stop_the_chain(error):
    attempt, calls = attempts({"a": error, "b": "ok-b"})
    with pytest.raises(VisionError) as exc:
        run_chain(["a", "b"], attempt)
    assert exc.value is error and calls == [("a", False)]


def test_unknown_model_is_skipped_but_alone_is_permanent():
    gone = VisionError("404", next_model=True)
    attempt, _ = attempts({"a": gone, "b": "ok-b"})
    assert run_chain(["a", "b"], attempt)[0] == "ok-b"
    attempt, _ = attempts({"a": gone})
    with pytest.raises(VisionError) as exc:
        run_chain(["a"], attempt)
    assert not exc.value.transient


class FakeModels:
    def __init__(self, outcomes):
        self.outcomes = list(outcomes)
        self.calls = 0

    def generate_content(self, model, contents, config):
        self.calls += 1
        outcome = self.outcomes.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return outcome


class FakeClient:
    def __init__(self, outcomes):
        self.models = FakeModels(outcomes)


def api_error(code, status, details=None):
    body = {"error": {"code": code, "message": "x", "status": status}}
    if details:
        body["error"]["details"] = details
    return errors.APIError(code, body)


class Response:
    text = '{"summary": "s"}'
    usage_metadata = None


def test_generate_without_retry_makes_one_request(monkeypatch):
    client = FakeClient([api_error(503, "UNAVAILABLE"), Response()])
    with pytest.raises(VisionError) as exc:
        _generate(client, "a", [], retry=False)
    assert exc.value.next_model and exc.value.transient and client.models.calls == 1


def test_generate_with_retry_waits_and_tries_again(monkeypatch):
    monkeypatch.setattr(vision.time, "sleep", lambda s: None)
    client = FakeClient([api_error(503, "UNAVAILABLE"), Response()])
    analysis, usage = _generate(client, "a", [], retry=True)
    assert analysis == {"summary": "s"} and usage["model"] == "a" and client.models.calls == 2


def test_generate_classifies_errors():
    quota = api_error(429, "RESOURCE_EXHAUSTED", [{"@type": "type.googleapis.com/google.rpc.RetryInfo",
                                                   "retryDelay": "36000s"}])
    with pytest.raises(VisionError) as exc:
        _generate(FakeClient([quota]), "a", [], retry=True)
    assert exc.value.retry_after == 36000 and exc.value.next_model
    with pytest.raises(VisionError) as exc:
        _generate(FakeClient([api_error(404, "NOT_FOUND")]), "a", [], retry=True)
    assert exc.value.next_model and not exc.value.transient
    with pytest.raises(VisionError) as exc:
        _generate(FakeClient([api_error(400, "INVALID_ARGUMENT")]), "a", [], retry=True)
    assert not exc.value.next_model and not exc.value.transient


def test_generate_bad_json_belongs_to_the_model():
    class Bad(Response):
        text = "not json"

    with pytest.raises(VisionError) as exc:
        _generate(FakeClient([Bad()]), "a", [], retry=False)
    assert exc.value.next_model and exc.value.transient
