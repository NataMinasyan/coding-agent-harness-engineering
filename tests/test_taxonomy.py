from harness_lab.taxonomy import label, max_consecutive_repeats


def msgs(*cmds):
    return [{"role": "assistant", "extra": {"actions": [{"command": c}]}} for c in cmds]


BASE = dict(exit_status="Submitted", messages=msgs("ls"), changed_files=["a.py"],
            pass_to_pass={"t": True}, reference_files=["a.py"])


def test_repeats():
    assert max_consecutive_repeats(["a", "b", "b", "b", "a"]) == 3


def test_labels_in_priority_order():
    assert label(resolved=True, **BASE) == "resolved"
    assert label(resolved=False, **{**BASE, "messages": msgs("ls", "ls", "ls")}) == "loop"
    assert label(resolved=False, **{**BASE, "exit_status": "LimitsExceeded"}) == "budget_exhausted"
    assert label(resolved=False, **{**BASE, "exit_status": "RepeatedFormatError"}) == "format_errors"
    assert label(resolved=False, **{**BASE, "exit_status": "RuntimeError"}) == "crashed"
    assert label(resolved=False, **{**BASE, "changed_files": []}) == "no_edit"
    assert label(resolved=False, **{**BASE, "pass_to_pass": {"t": False}}) == "broken_tests"
    assert label(resolved=False, **{**BASE, "changed_files": ["b.py"]}) == "wrong_file"
    assert label(resolved=False, **BASE) == "wrong_edit"
