"""First-pass automatic failure labels. Humans check a sample (plan, Day 6: 30 trajectories,
labelled by all three of us, agreement measured) and fix these rules where they disagree.

Exactly one label per task, checked in this order:
  resolved          all hidden and existing tests pass
  loop              the same command ran LOOP_REPEATS times in a row
  budget_exhausted  hit the step or time limit
  format_errors     gave up after repeated badly formatted answers
  crashed           harness or model error (exception during the run)
  no_edit           finished without changing any file
  broken_tests      a test that passed before now fails (pass-to-pass)
  wrong_file        changed none of the files the reference fix changes
  wrong_edit        changed the right file(s), but the hidden tests still fail
"""

from __future__ import annotations

LABELS = (
    "resolved", "loop", "budget_exhausted", "format_errors", "crashed",
    "no_edit", "broken_tests", "wrong_file", "wrong_edit",
)
LOOP_REPEATS = 3


def commands(messages: list[dict]) -> list[str]:
    out = []
    for m in messages:
        if m.get("role") == "assistant":
            out += [a.get("command", "").strip() for a in m.get("extra", {}).get("actions", [])]
    return out


def max_consecutive_repeats(cmds: list[str]) -> int:
    best = run = 0
    prev = None
    for c in cmds:
        run = run + 1 if c == prev else 1
        best, prev = max(best, run), c
    return best


def label(*, resolved: bool, exit_status: str, messages: list[dict], changed_files: list[str],
          pass_to_pass: dict[str, bool], reference_files: list[str]) -> str:
    if resolved:
        return "resolved"
    if max_consecutive_repeats(commands(messages)) >= LOOP_REPEATS:
        return "loop"
    if exit_status in ("LimitsExceeded", "TimeExceeded"):
        return "budget_exhausted"
    if exit_status == "RepeatedFormatError":
        return "format_errors"
    if exit_status not in ("Submitted", ""):
        return "crashed"
    if not changed_files:
        return "no_edit"
    if pass_to_pass and not all(pass_to_pass.values()):
        return "broken_tests"
    if reference_files and not set(changed_files) & set(reference_files):
        return "wrong_file"
    return "wrong_edit"
