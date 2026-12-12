"""LiveCodeBench grader and adapter. Synthetic problems always run; real ones need the dataset
(`uv run python scripts/livecodebench.py fetch`) and are skipped without it."""

import base64
import json
import pickle
import zlib
from pathlib import Path

import pytest

from harness_lab.evaluate import evaluate
from harness_lab.tasks.lcb_grader import grade, stdin_matches
from harness_lab.tasks.livecodebench import DATA_DIR, DATA_FILE, decode_private, load_problems, materialize, to_task


def sol(tmp_path: Path, code: str) -> Path:
    p = tmp_path / "solution.py"
    p.write_text(code)
    return p


# --- grader ---------------------------------------------------------------------------------
def test_stdin_comparison_rules():
    assert stdin_matches("3\n", "3")
    assert stdin_matches("  1 2 \n3\n\n", "1 2\n3")
    assert stdin_matches("1.0 2", "1 2.00")          # Decimal equality
    assert not stdin_matches("0.3333", "0.33333")    # no tolerance
    assert not stdin_matches("Yes", "yes")
    assert not stdin_matches("1\n2", "1")


def test_stdin_program(tmp_path):
    tests = [{"input": "2 3\n", "output": "5\n", "testtype": "stdin"},
             {"input": "10 -4\n", "output": "6\n", "testtype": "stdin"}]
    good = sol(tmp_path, "a, b = map(int, input().split())\nprint(a + b)\n")
    assert [r["ok"] for r in grade(good, tests, None)] == [True, True]
    bad = sol(tmp_path, "a, b = map(int, input().split())\nprint(a * b)\n")
    assert [r["ok"] for r in grade(bad, tests, None)] == [False, False]


def test_functional_uses_import_block_and_lists(tmp_path):
    tests = [{"input": "[3, 1, 2]\n2", "output": "[1, 2]", "testtype": "functional"}]
    code = "class Solution:\n    def smallest(self, nums: List[int], k: int) -> List[int]:\n        return tuple(nsmallest(k, nums))\n"
    assert grade(sol(tmp_path, code), tests, "smallest")[0]["ok"]  # List, nsmallest from the import block; tuple -> list


def test_crash_and_timeout_fail(tmp_path):
    tests = [{"input": "1", "output": "1", "testtype": "stdin"}]
    assert not grade(sol(tmp_path, "raise SystemError('boom')\n"), tests, None)[0]["ok"]
    r = grade(sol(tmp_path, "while True: pass\n"), tests, None, timeout=1)[0]
    assert not r["ok"] and "timeout" in r["why"]


def test_private_tests_decode_and_refuse_objects():
    payload = json.dumps([{"input": "1", "output": "2", "testtype": "stdin"}])
    enc = base64.b64encode(zlib.compress(pickle.dumps(payload))).decode()
    assert decode_private(enc)[0]["output"] == "2"
    evil = base64.b64encode(zlib.compress(pickle.dumps(Path("/tmp")))).decode()
    with pytest.raises(pickle.UnpicklingError):
        decode_private(evil)


# --- adapter + evaluator on a synthetic row ---------------------------------------------------
ROW = {
    "question_title": "Add", "question_content": "Print A+B.", "platform": "atcoder", "question_id": "zz001_a",
    "contest_id": "zz001", "contest_date": "2025-02-01T00:00:00", "starter_code": "", "difficulty": "easy",
    "public_test_cases": json.dumps([{"input": "1 2\n", "output": "3\n", "testtype": "stdin"}]),
    "private_test_cases": json.dumps([{"input": "5 5\n", "output": "10\n", "testtype": "stdin"}]),
    "metadata": "{}",
}


def test_workspace_has_examples_but_not_private_tests(tmp_path):
    tdir = materialize(ROW, root=tmp_path)
    files = sorted(p.name for p in (tdir / "repo").iterdir())
    assert files == ["problem.md", "public_tests.json", "run_examples.py", "solution.py"]
    assert "5 5" not in (tdir / "repo" / "public_tests.json").read_text()
    assert len(json.loads((tdir / "hidden_tests.json").read_text())["tests"]) == 2


def test_evaluate_uses_public_and_private(tmp_path):
    tdir = materialize(ROW, root=tmp_path)
    task = to_task(ROW, tdir)
    repo = tdir / "repo"
    assert not evaluate(task, repo).resolved  # empty solution
    (repo / "solution.py").write_text("print(3)\n")  # passes the example only
    ev = evaluate(task, repo)
    assert ev.fail_to_pass == {"test_0": True, "test_1": False} and not ev.resolved
    (repo / "solution.py").write_text("a, b = map(int, input().split())\nprint(a + b)\n")
    assert evaluate(task, repo).resolved


# --- real problems ----------------------------------------------------------------------------
needs_data = pytest.mark.skipif(not (DATA_DIR / DATA_FILE).exists(), reason="LCB dataset not fetched")


@needs_data
@pytest.mark.parametrize("qid,code", [
    ("abc387_b", "x = int(input())\nprint(sum(i * j for i in range(1, 10) for j in range(1, 10) if i * j != x))\n"),
    ("3731", "class Solution:\n    def subarraySum(self, nums: List[int]) -> int:\n"
             "        return sum(sum(nums[max(0, i - v):i + 1]) for i, v in enumerate(nums))\n"),
])
def test_real_problem_reference_solution(qid, code, tmp_path):
    (task,) = load_problems([qid])
    repo = tmp_path / "repo"
    import shutil
    shutil.copytree(task.repo_dir, repo)
    assert not evaluate(task, repo).resolved  # untouched stub
    (repo / "solution.py").write_text(code)
    ev = evaluate(task, repo)
    assert ev.resolved, ev
    assert len(ev.fail_to_pass) > 3  # private tests ran, not just the examples
