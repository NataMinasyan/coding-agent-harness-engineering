"""Decide whether a task is resolved.

Fixtures: copy the agent's final repo, overlay the hidden tests, run pytest with .task-env's
Python. Resolved = every fail-to-pass test passes AND every pass-to-pass test still passes.
The agent's workspace is never modified.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import tempfile
from dataclasses import asdict, dataclass, field
from pathlib import Path

from harness_lab.tasks import Task
from harness_lab.workspace import task_python

EVAL_TIMEOUT_S = 300
_OUTCOME = re.compile(r"^(PASSED|FAILED|ERROR|XFAIL|XPASS|SKIPPED)\s+(\S+)", re.M)


@dataclass
class EvalResult:
    resolved: bool
    fail_to_pass: dict[str, bool] = field(default_factory=dict)
    pass_to_pass: dict[str, bool] = field(default_factory=dict)
    error: str | None = None

    def to_dict(self) -> dict:
        return asdict(self)


def run_pytest(repo: Path, test_ids: list[str], timeout: int = EVAL_TIMEOUT_S) -> tuple[dict[str, bool], str]:
    """Run the given pytest node ids; return {id: passed} and the raw output.
    A test that didn't run (collection error, timeout) counts as not passed."""
    if not test_ids:
        return {}, ""
    cmd = [str(task_python()), "-m", "pytest", "-q", "-rA", "-p", "no:cacheprovider", "--no-header", *test_ids]
    try:
        proc = subprocess.run(
            cmd, cwd=repo, capture_output=True, text=True, timeout=timeout,
            env={"PATH": "/usr/bin:/bin", "PYTHONDONTWRITEBYTECODE": "1", "HOME": str(repo)},
        )
        out = proc.stdout + proc.stderr
    except subprocess.TimeoutExpired as e:
        out = f"TIMEOUT after {timeout}s\n{e.stdout or ''}"
    seen = {nid: status in ("PASSED", "XFAIL") for status, nid in _OUTCOME.findall(out)}
    return {tid: seen.get(tid, False) for tid in test_ids}, out


def evaluate_fixture(task: Task, repo_dir: Path) -> EvalResult:
    tmp = Path(tempfile.mkdtemp(prefix="hl-eval-"))
    try:
        repo = tmp / "repo"
        shutil.copytree(repo_dir, repo, ignore=shutil.ignore_patterns(".git"))
        shutil.copytree(task.meta["hidden_tests_dir"], repo, dirs_exist_ok=True)
        f2p_ids, p2p_ids = task.meta["fail_to_pass"], task.meta["pass_to_pass"]
        results, out = run_pytest(repo, f2p_ids + p2p_ids)
        f2p = {t: results[t] for t in f2p_ids}
        p2p = {t: results[t] for t in p2p_ids}
        # No per-test outcome lines at all = pytest never got to run tests (syntax error, timeout...)
        error = None if _OUTCOME.search(out) else out[-2000:]
        return EvalResult(resolved=all(f2p.values()) and all(p2p.values()), fail_to_pass=f2p, pass_to_pass=p2p, error=error)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def evaluate_livecodebench(task: Task, repo_dir: Path) -> EvalResult:
    """All tests (public + private) against a copy of the agent's solution.py, with our LCB grader
    run by .task-env's Python. Resolved = every test passes."""
    from harness_lab.tasks.livecodebench import GRADER, TEST_TIMEOUT_S

    spec = json.loads(Path(task.meta["hidden_tests_file"]).read_text())
    tmp = Path(tempfile.mkdtemp(prefix="hl-eval-"))
    try:
        shutil.copy2(repo_dir / "solution.py", tmp / "solution.py")
        budget = (TEST_TIMEOUT_S + 2) * len(spec["tests"]) + 30
        proc = subprocess.run(
            [str(task_python()), str(GRADER), task.meta["hidden_tests_file"], "--solution", "solution.py",
             "--json", "--timeout", str(TEST_TIMEOUT_S)],
            cwd=tmp, capture_output=True, text=True, timeout=budget,
            env={"PATH": "/usr/bin:/bin", "PYTHONDONTWRITEBYTECODE": "1", "HOME": str(tmp)},
        )
        try:
            results = json.loads(proc.stdout)
        except json.JSONDecodeError:
            return EvalResult(resolved=False, error=(proc.stdout + proc.stderr)[-2000:])
        tests = {f"test_{i}": r["ok"] for i, r in enumerate(results)}
        return EvalResult(resolved=bool(tests) and all(tests.values()), fail_to_pass=tests)
    except FileNotFoundError:
        return EvalResult(resolved=False, error="solution.py missing")
    except subprocess.TimeoutExpired:
        return EvalResult(resolved=False, error="grader timed out")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def evaluate(task: Task, repo_dir: Path) -> EvalResult:
    if task.task_set == "fixtures":
        return evaluate_fixture(task, repo_dir)
    if task.task_set == "livecodebench":
        return evaluate_livecodebench(task, repo_dir)
    raise NotImplementedError(f"no evaluator for task set {task.task_set!r} yet")
