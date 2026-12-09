"""The whole pipeline on the example fixture with a fake model (no network, no quota)."""

import gzip
import json

import harness_lab.run as run_mod
from harness_lab import REPO_ROOT

FIX_CMD = """```mswea_bash_command
cat > textstats/tokenize.py <<'EOF'
import string

_STRIP = string.punctuation


def words(text):
    stripped = (t.strip(_STRIP).lower() for t in text.split())
    return [w for w in stripped if w]
EOF
```"""


def run(tmp_path, model_cfg, harness="baseline", run_no=1, extra=()):
    return run_mod.main([
        "--model", str(model_cfg), "--harness", str(REPO_ROOT / "configs" / "harness" / f"{harness}.yaml"),
        "--tasks", "fixtures", "--run", str(run_no),
        "--task-ids", "fx000-example-word-count", "--include-examples",
        "--results-dir", str(tmp_path / "results"), "--cache-dir", str(tmp_path / "cache"), *extra,
    ])


def rows(tmp_path):
    (f,) = (tmp_path / "results").glob("*/results.jsonl")
    return [json.loads(line) for line in f.read_text().splitlines()]


def test_immediate_submit_is_no_edit(tmp_path, mock_model_config):
    assert run(tmp_path, mock_model_config()) == 0
    (r,) = rows(tmp_path)
    assert r["resolved"] is False and r["failure_label"] == "no_edit"
    assert r["exit_status"] == "Submitted" and r["steps"] == 1
    (out,) = (tmp_path / "results").iterdir()
    meta = json.loads((out / "meta.json").read_text())
    assert meta["model"]["name"] == "mock" and meta["harness"]["name"] == "baseline"
    traj = json.loads(gzip.open(out / "trajectories" / "fx000-example-word-count.json.gz", "rt").read())
    assert traj["info"]["harness_lab"]["row"]["task_id"] == "fx000-example-word-count"


def test_model_that_repeats_the_fix_is_resolved_but_loops_into_budget(tmp_path, mock_model_config):
    """The mock always sends the same fix command, so it never submits: the step budget stops it,
    and the evaluator still sees the (correct) edit."""
    assert run(tmp_path, mock_model_config(FIX_CMD), harness="budget-15") == 0
    (r,) = rows(tmp_path)
    assert r["exit_status"] == "LimitsExceeded" and r["steps"] == 15
    assert r["resolved"] is True and r["failure_label"] == "resolved"
    assert r["changed_files"] == ["textstats/tokenize.py"]


def test_results_are_append_only_and_resumable(tmp_path, mock_model_config):
    cfg = mock_model_config()
    assert run(tmp_path, cfg) == 0
    assert run(tmp_path, cfg) == 1                     # refused: folder exists
    assert run(tmp_path, cfg, extra=["--resume"]) == 0  # nothing left to do
    assert len(rows(tmp_path)) == 1


def test_planning_agent_adds_one_counted_call(tmp_path, mock_model_config):
    assert run(tmp_path, mock_model_config(), harness="planning") == 0
    (r,) = rows(tmp_path)
    assert r["steps"] == 2 and r["model_calls"] == 2


EDIT_CMD = """```mswea_bash_command
edit textstats/tokenize.py <<'EOF'
<<<<<<< SEARCH
    return [token.strip(_STRIP).lower() for token in text.split(" ")]
=======
    stripped = (token.strip(_STRIP).lower() for token in text.split())
    return [word for word in stripped if word]
>>>>>>> REPLACE
EOF
```"""


def test_edit_tool_only_exists_in_the_tools_harness(tmp_path, mock_model_config):
    assert run(tmp_path / "a", mock_model_config(EDIT_CMD), harness="budget-15") == 0
    (r,) = rows(tmp_path / "a")
    assert r["resolved"] is False  # baseline: `edit` is not on PATH
    assert run(tmp_path / "b", mock_model_config(EDIT_CMD), harness="tools") == 0
    (r,) = rows(tmp_path / "b")
    assert r["resolved"] is True and r["changed_files"] == ["textstats/tokenize.py"]


def test_smoke_runs_overwrite(tmp_path, mock_model_config):
    cfg = mock_model_config()
    assert run(tmp_path, cfg, extra=["--smoke"]) == 0
    assert run(tmp_path, cfg, extra=["--smoke"]) == 0  # scratch folder is replaced, not refused
