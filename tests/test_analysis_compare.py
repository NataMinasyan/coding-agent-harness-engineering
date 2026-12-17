"""analysis/compare.py: infra labels, paired differences, loading results (no API calls)."""

import gzip
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "analysis"))
import compare  # noqa: E402


def row(task_id, resolved, exit_status="Submitted", label=None, task_set="fixtures", **kw):
    return {"task_id": task_id, "task_set": task_set, "model": "m", "harness": "h", "run": 1,
            "resolved": resolved, "exit_status": exit_status,
            "failure_label": label or ("resolved" if resolved else "wrong_edit"),
            "steps": 3, "model_calls": 3, "cache_hits": 0, "prompt_tokens": 10,
            "completion_tokens": 5, "wall_clock_s": 1.0, "model_latency_s": 0.5, **kw}


def test_clean_label_separates_api_and_time_limit_failures():
    assert compare.clean_label(row("a", True, "TimeExceeded")) == "resolved"  # fix was in place
    assert compare.clean_label(row("a", False, "RateLimitError", "crashed")) == "api_error"
    assert compare.clean_label(row("a", False, "Timeout", "crashed")) == "api_error"
    assert compare.clean_label(row("a", False, "TimeExceeded", "loop")) == "time_limit"
    assert compare.clean_label(row("a", False, "LimitsExceeded", "budget_exhausted")) == "budget_exhausted"
    assert compare.clean_label(row("a", False, "RepeatedFormatError", "format_errors")) == "format_errors"


def test_paired_counts_wins_losses_and_excludes_infra_when_clean():
    base = {"a": row("a", False), "b": row("b", True), "c": row("c", False, "Timeout", "crashed"),
            "d": row("d", True)}
    other = {"a": row("a", True), "b": row("b", False), "c": row("c", True), "d": row("d", True)}
    rng = random.Random(0)

    raw = compare.paired(base, other, clean=False, rng=rng)
    assert (raw["n"], raw["wins"], raw["losses"], raw["excluded"]) == (4, 2, 1, 0)
    assert raw["diff"] == 0.25

    clean = compare.paired(base, other, clean=True, rng=rng)
    assert (clean["n"], clean["wins"], clean["losses"], clean["excluded"]) == (3, 1, 1, 1)
    assert clean["diff"] == 0.0
    assert clean["ci95_low"] <= 0.0 <= clean["ci95_high"]


def test_identical_runs_have_zero_difference_and_zero_width_ci():
    base = {t: row(t, t != "c") for t in "abcde"}
    p = compare.paired(base, dict(base), clean=False, rng=random.Random(0))
    assert p["diff"] == p["ci95_low"] == p["ci95_high"] == 0.0


def test_load_runs_reads_compaction_events_from_trajectories(tmp_path):
    run = tmp_path / "2026-01-01_m_h_fixtures_run1"
    (run / "trajectories").mkdir(parents=True)
    rows = [row("a", True), row("b", False)]
    (run / "results.jsonl").write_text("\n".join(json.dumps(r) for r in rows) + "\n")
    for tid, events in (("a", [{"at_step": 5}]), ("b", [])):
        with gzip.open(run / "trajectories" / f"{tid}.json.gz", "wt") as f:
            json.dump({"info": {"compaction": {"events": events}}, "messages": []}, f)

    runs = compare.load_runs(tmp_path)
    by_task = runs[("fixtures", "m", "h")]
    assert by_task["a"]["compaction_triggered"] is True
    assert by_task["b"]["compaction_triggered"] is False

    (config,) = compare.config_table(runs, random.Random(0))
    assert (config["tasks"], config["resolved"], config["compaction_triggered"]) == (2, 1, 1)


def test_load_runs_counts_format_errors(tmp_path):
    run = tmp_path / "2026-01-01_m_h_fixtures_run1"
    (run / "trajectories").mkdir(parents=True)
    (run / "results.jsonl").write_text(json.dumps(row("a", True)) + "\n" + json.dumps(row("b", True)) + "\n")
    rejected = {"role": "user", "content": "Format error: Expected exactly 1 action, found 0."}
    normal = {"role": "user", "content": "<returncode>0</returncode>"}
    quoted = {"role": "assistant", "content": "Format error: is what I would get"}  # not the harness
    for tid, msgs in (("a", [normal, rejected, normal, rejected]), ("b", [normal, quoted])):
        with gzip.open(run / "trajectories" / f"{tid}.json.gz", "wt") as f:
            json.dump({"info": {}, "messages": msgs}, f)

    by_task = compare.load_runs(tmp_path)[("fixtures", "m", "h")]
    assert by_task["a"]["format_errors"] == 2
    assert by_task["b"]["format_errors"] == 0
    assert by_task["a"]["compaction_triggered"] is None
