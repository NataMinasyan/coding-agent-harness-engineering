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
