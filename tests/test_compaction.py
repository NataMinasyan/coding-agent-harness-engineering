"""Ablation D (agents/compaction.py) with a fake model whose every command prints a lot."""

import gzip
import json

import pytest
import yaml

import harness_lab.run as run_mod
from harness_lab import REPO_ROOT

LOUD = "```mswea_bash_command\npython -c \"print('x' * 9000)\"\n```"
HARNESS_DIR = REPO_ROOT / "configs" / "harness"


def run(tmp_path, model_cfg, harness: str, **agent_overrides):
    cfg = tmp_path / f"{harness}-test.yaml"
    cfg.write_text(yaml.safe_dump({
        "name": f"{harness}-test", "extends": str(HARNESS_DIR / f"{harness}.yaml"),
        "agent": {"step_limit": 10, **agent_overrides},
    }))
    assert run_mod.main([
        "--model", str(model_cfg), "--harness", str(cfg), "--tasks", "fixtures",
        "--task-ids", "fx000-example-word-count", "--include-examples",
        "--results-dir", str(tmp_path / "results"), "--cache-dir", str(tmp_path / "cache"),
    ]) == 0
    (out,) = (tmp_path / "results").iterdir()
    row = json.loads((out / "results.jsonl").read_text())
    traj = json.loads(gzip.open(out / "trajectories" / "fx000-example-word-count.json.gz", "rt").read())
    return row, traj


def sent_sizes(tmp_path):
    """Characters of every request that reached the (mock) model, read from the cache."""
    return [sum(len(str(m.get("content") or "")) for m in json.loads(p.read_text())["messages"])
            for p in sorted((tmp_path / "cache").rglob("*.json"), key=lambda p: json.loads(p.read_text())["created"])]


@pytest.mark.parametrize("strategy", ["summarize", "mask"])
def test_compaction_bounds_what_the_model_sees(tmp_path, mock_model_config, strategy):
    harness = "compact-summary" if strategy == "summarize" else "compact-mask"
    row, traj = run(tmp_path, mock_model_config(LOUD), harness, trigger_chars=20_000, keep_last=2)
    events = traj["info"]["compaction"]["events"]
    assert events, "should have compacted at least once"
    assert all(e["chars_after"] < e["chars_before"] for e in events)
    assert row["steps"] == 10 and row["exit_status"] == "LimitsExceeded"
    # Summary calls are extra model calls but not steps; masking makes no extra calls.
    extra_calls = row["model_calls"] - row["steps"]
    assert extra_calls == (len(events) if strategy == "summarize" else 0)
    # The full history is still in the trajectory: 2 + 10 assistant/observation pairs + exit.
    assert len(traj["messages"]) == 2 + 2 * 10 + 1


def test_baseline_sends_everything(tmp_path, mock_model_config):
    row, _ = run(tmp_path, mock_model_config(LOUD), "baseline")
    sizes = sent_sizes(tmp_path)
    assert row["model_calls"] == 10 and sizes == sorted(sizes) and sizes[-1] > 80_000


def test_mask_keeps_commands_and_drops_old_outputs(tmp_path, mock_model_config):
    run(tmp_path, mock_model_config(LOUD), "compact-mask", trigger_chars=20_000, keep_last=2)
    last = max((tmp_path / "cache").rglob("*.json"), key=lambda p: json.loads(p.read_text())["created"])
    msgs = json.loads(last.read_text())["messages"]
    assert sum("removed to save space" in str(m["content"]) for m in msgs) >= 5
    assert sum(m["role"] == "assistant" for m in msgs) == 9  # every earlier command is still there
    assert sum(len(str(m["content"])) for m in msgs) < 30_000


def test_no_compaction_below_trigger(tmp_path, mock_model_config):
    row, traj = run(tmp_path, mock_model_config(), "compact-summary")  # submits at once
    assert traj["info"]["compaction"]["events"] == [] and row["model_calls"] == 1
