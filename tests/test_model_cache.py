import json

from harness_lab.model import CachedModel

MSGS = [{"role": "user", "content": "hi"}]


def make(tmp_path, run_id=1, secrets=None):
    return CachedModel(
        model_name="openai/mock-model",
        model_kwargs={"mock_response": "```mswea_bash_command\nls\n```"},
        run_id=run_id,
        cache_dir=tmp_path,
        secrets=secrets or {},
    )


def test_second_identical_call_is_a_cache_hit(tmp_path):
    m = make(tmp_path)
    m.query(MSGS)
    m.query(MSGS)
    assert [c["cache_hit"] for c in m.call_log] == [False, True]
    assert m.stats()["api_calls"] == 1


def test_cache_survives_a_new_process_object(tmp_path):
    make(tmp_path).query(MSGS)
    m2 = make(tmp_path)
    msg = m2.query(MSGS)
    assert m2.call_log[0]["cache_hit"]
    assert msg["extra"]["actions"] == [{"command": "ls"}]


def test_run_number_is_part_of_the_key(tmp_path):
    make(tmp_path, run_id=1).query(MSGS)
    m2 = make(tmp_path, run_id=2)
    m2.query(MSGS)
    assert not m2.call_log[0]["cache_hit"]


def test_secrets_are_never_saved(tmp_path):
    m = make(tmp_path, secrets={"api_key": "sk-SECRET-123"})
    # mock_response ignores the key, but it is still passed per call
    m.query(MSGS)
    saved = json.dumps(m.serialize()) + "".join(p.read_text() for p in tmp_path.rglob("*.json"))
    assert "sk-SECRET-123" not in saved


def _spy_completion(monkeypatch, fail_first_with=None):
    """Wrap litellm.completion: record kwargs, optionally raise once before answering."""
    import litellm

    real = litellm.completion
    calls = []

    def spy(**kwargs):
        calls.append(kwargs)
        if fail_first_with is not None and len(calls) == 1:
            raise fail_first_with
        return real(**kwargs)

    monkeypatch.setattr(litellm, "completion", spy)
    return calls


def test_every_request_has_a_timeout(monkeypatch, tmp_path):
    calls = _spy_completion(monkeypatch)
    m = make(tmp_path)
    m.query(MSGS)
    assert calls[0]["timeout"] == m.config.request_timeout_s == 300.0
    assert calls[0]["max_retries"] == 0  # no hidden client retries on top of query()'s


def test_timeout_is_not_part_of_the_cache_key(tmp_path):
    make(tmp_path).query(MSGS)
    m2 = CachedModel(
        model_name="openai/mock-model",
        model_kwargs={"mock_response": "```mswea_bash_command\nls\n```"},
        cache_dir=tmp_path,
        request_timeout_s=42,
    )
    m2.query(MSGS)
    assert m2.call_log[0]["cache_hit"]


def test_a_timed_out_request_is_retried(monkeypatch, tmp_path):
    import litellm

    stalled = litellm.Timeout(message="stalled", model="mock-model", llm_provider="openai")
    calls = _spy_completion(monkeypatch, fail_first_with=stalled)
    m = make(tmp_path)
    msg = m.query(MSGS)  # first attempt times out, the retry answers (waits ~4 s: tenacity backoff)
    assert len(calls) == 2
    assert msg["extra"]["actions"] == [{"command": "ls"}]
