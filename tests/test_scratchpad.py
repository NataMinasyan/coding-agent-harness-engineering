"""Stretch goal: scratchpad memory (agents/scratchpad.py), with a fake model."""

import gzip
import json

import yaml

import harness_lab.run as run_mod
from harness_lab import REPO_ROOT

HARNESS = REPO_ROOT / "configs" / "harness" / "scratchpad.yaml"
WRITE_NOTES = "```mswea_bash_command\necho 'bug is in wc.py' >> ~/NOTES.md\n```"
LS = "```mswea_bash_command\nls\n```"


def run(tmp_path, model_cfg, **agent_overrides):
    cfg = tmp_path / "scratchpad-test.yaml"
    cfg.write_text(yaml.safe_dump({
        "name": "scratchpad-test", "extends": str(HARNESS), "agent": {"step_limit": 3, **agent_overrides},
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


def test_instructions_are_in_the_task_prompt(tmp_path, mock_model_config):
    _, traj = run(tmp_path, mock_model_config())
    assert "~/NOTES.md" in traj["messages"][1]["content"]


def test_notes_are_shown_after_every_command_and_stay_out_of_the_patch(tmp_path, mock_model_config):
    row, traj = run(tmp_path, mock_model_config(WRITE_NOTES))
    observations = [m for m in traj["messages"] if m["role"] == "user"][1:]
    assert len(observations) == 3
    assert all("<scratchpad" in m["content"] for m in observations)
    assert observations[-1]["content"].count("bug is in wc.py") == 3  # appended three times
    assert row["changed_files"] == []  # ~/NOTES.md lives outside the repo
    info = traj["info"]["scratchpad"]
    assert info["updates_at_steps"] == [1, 2, 3]
    assert info["final_notes"].count("bug is in wc.py") == 3


def test_empty_notes_and_length_cap(tmp_path, mock_model_config):
    _, traj = run(tmp_path, mock_model_config(LS), step_limit=1)
    assert "(empty)" in traj["messages"][3]["content"]
    assert "Your notes are empty" in traj["messages"][3]["content"]
    assert traj["info"]["scratchpad"]["updates_at_steps"] == []
    assert traj["info"]["scratchpad"]["reminders"] == 1

    (tmp_path / "b").mkdir()
    big = "```mswea_bash_command\npython -c \"print('n' * 9000)\" > ~/NOTES.md\n```"
    _, traj = run(tmp_path / "b", mock_model_config(big), step_limit=1, scratchpad_max_chars=100)
    content = traj["messages"][3]["content"]
    assert "notes cut" in content and "n" * 101 not in content.split("<scratchpad")[1]


def test_reminder_when_notes_go_stale(tmp_path, mock_model_config):
    same = "```mswea_bash_command\necho 'plan: fix wc.py' > ~/NOTES.md\n```"  # same notes every step
    _, traj = run(tmp_path, mock_model_config(same), step_limit=6, scratchpad_stale_after=2)
    observations = [m["content"] for m in traj["messages"] if m["role"] == "user"][1:]
    stale = [i + 1 for i, c in enumerate(observations) if "haven't changed in" in c]
    assert stale == [3, 5]  # changed at step 1; reminded 2 and 4 steps later
    assert traj["info"]["scratchpad"]["updates_at_steps"] == [1]
    assert traj["info"]["scratchpad"]["reminders"] == 2
