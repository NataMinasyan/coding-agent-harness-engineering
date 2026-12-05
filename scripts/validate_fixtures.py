"""Check every fixture in tasks/fixtures/ (ADR 0001, "Validation").

For each fixture:
  1. the folder has every required file and meta.yaml has every required key;
  2. on the ORIGINAL repo: every fail-to-pass test fails, every pass-to-pass test passes;
  3. with reference.patch applied: every test passes.
A fixture that fails any check must not be used in experiments.

    python scripts/validate_fixtures.py [fx001 fx002 ...]
"""

from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from harness_lab.evaluate import evaluate_fixture
from harness_lab.tasks.fixtures import FIXTURES_DIR, fixture_problems, load_fixture


def check(fdir: Path) -> list[str]:
    problems = fixture_problems(fdir)
    if problems:
        return problems
    task = load_fixture(fdir)

    before = evaluate_fixture(task, task.repo_dir)
    problems += [f"fail-to-pass test already passes before the fix: {t}" for t, ok in before.fail_to_pass.items() if ok]
    problems += [f"pass-to-pass test fails before the fix: {t}" for t, ok in before.pass_to_pass.items() if not ok]

    tmp = Path(tempfile.mkdtemp(prefix="hl-validate-"))
    try:
        fixed = tmp / "repo"
        shutil.copytree(task.repo_dir, fixed)
        applied = subprocess.run(["git", "apply", str(fdir / "reference.patch")], cwd=fixed, capture_output=True, text=True)
        if applied.returncode != 0:
            return problems + [f"reference.patch does not apply: {applied.stderr.strip()}"]
        after = evaluate_fixture(task, fixed)
        problems += [f"test fails WITH the reference fix: {t}" for t, ok in {**after.fail_to_pass, **after.pass_to_pass}.items() if not ok]
        if after.error:
            problems.append(f"pytest did not run cleanly: {after.error[-300:]}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return problems


def main(argv: list[str]) -> int:
    dirs = [FIXTURES_DIR / name for name in argv] if argv else sorted(
        p for p in FIXTURES_DIR.iterdir() if p.is_dir() and p.name.startswith("fx")
    )
    bad = 0
    for fdir in dirs:
        problems = check(fdir)
        print(f"{'OK  ' if not problems else 'FAIL'} {fdir.name}")
        for msg in problems:
            print(f"       - {msg}")
        bad += bool(problems)
    counted = [d for d in dirs if "example: true" not in (d / "meta.yaml").read_text()] if dirs else []
    print(f"\n{len(dirs) - bad}/{len(dirs)} valid; {len(counted)} non-example fixture(s) (target: >= 20)")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
