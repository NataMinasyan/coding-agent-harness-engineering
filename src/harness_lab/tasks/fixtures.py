"""Hand-made repository fixtures in tasks/fixtures/<id>/ (format: tasks/fixtures/README.md)."""

from __future__ import annotations

from pathlib import Path

import yaml

from harness_lab import REPO_ROOT
from harness_lab.tasks import Task

FIXTURES_DIR = REPO_ROOT / "tasks" / "fixtures"
REQUIRED_FILES = ("repo", "issue.md", "hidden_tests", "tests.yaml", "reference.patch", "meta.yaml")
REQUIRED_META = ("source", "license", "difficulty", "files_touched")


def fixture_problems(fdir: Path) -> list[str]:
    """Structural problems with one fixture folder (empty list = OK)."""
    problems = [f"missing {name}" for name in REQUIRED_FILES if not (fdir / name).exists()]
    if (fdir / "meta.yaml").exists():
        meta = yaml.safe_load((fdir / "meta.yaml").read_text()) or {}
        problems += [f"meta.yaml lacks '{k}'" for k in REQUIRED_META if k not in meta]
    if (fdir / "tests.yaml").exists():
        tests = yaml.safe_load((fdir / "tests.yaml").read_text()) or {}
        if not tests.get("fail_to_pass"):
            problems.append("tests.yaml has no fail_to_pass tests")
    return problems


def load_fixture(fdir: Path) -> Task:
    problems = fixture_problems(fdir)
    if problems:
        raise ValueError(f"fixture {fdir.name}: " + "; ".join(problems))
    meta = yaml.safe_load((fdir / "meta.yaml").read_text())
    tests = yaml.safe_load((fdir / "tests.yaml").read_text())
    return Task(
        task_id=fdir.name,
        task_set="fixtures",
        problem_statement=(fdir / "issue.md").read_text().strip(),
        repo_dir=fdir / "repo",
        meta={
            **meta,
            "fixture_dir": str(fdir),
            "hidden_tests_dir": str(fdir / "hidden_tests"),
            "reference_patch": str(fdir / "reference.patch"),
            "fail_to_pass": list(tests.get("fail_to_pass") or []),
            "pass_to_pass": list(tests.get("pass_to_pass") or []),
        },
    )


def load_fixtures(root: Path = FIXTURES_DIR, include_examples: bool = False) -> list[Task]:
    tasks = []
    for fdir in sorted(p for p in root.iterdir() if p.is_dir() and p.name.startswith("fx")):
        task = load_fixture(fdir)
        if task.meta.get("example") and not include_examples:
            continue
        tasks.append(task)
    return tasks
