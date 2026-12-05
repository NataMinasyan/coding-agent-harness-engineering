"""One Task type for both task sets (ADR 0001, rule 3): the harness never knows where a task came from."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

TASK_SETS = ("fixtures", "livecodebench")


@dataclass
class Task:
    task_id: str
    task_set: str                 # "fixtures" | "livecodebench"
    problem_statement: str        # what the agent receives as {{task}}
    repo_dir: Path                # copied into the workspace before the agent starts
    meta: dict[str, Any] = field(default_factory=dict)


def load_tasks(task_set: str, ids: list[str] | None = None, include_examples: bool = False) -> list[Task]:
    if task_set == "fixtures":
        from harness_lab.tasks.fixtures import load_fixtures

        tasks = load_fixtures(include_examples=include_examples)
    elif task_set == "livecodebench":
        from harness_lab.tasks.livecodebench import load_problems

        tasks = load_problems()
    else:
        raise ValueError(f"unknown task set {task_set!r}; choose from {TASK_SETS}")
    if ids:
        wanted = set(ids)
        tasks = [t for t in tasks if t.task_id in wanted]
        missing = wanted - {t.task_id for t in tasks}
        if missing:
            raise ValueError(f"unknown task ids: {sorted(missing)}")
    return tasks
