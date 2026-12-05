"""LiveCodeBench problems as agent tasks. NOT IMPLEMENTED YET: open question in ADR 0001.

Plan (Day 1-2 spike, eval and infra engineer):
1. Find out how NeMo Gym's `livecodebench` environment exposes its verifier for a solution
   written by an agent (rather than by a single model response).
2. Fallback if that is awkward: load the LiveCodeBench dataset directly and run its test cases
   with our own evaluator (harness_lab.evaluate).

Either way, each problem id in tasks/livecodebench/problem_ids.txt becomes a Task whose repo_dir
holds problem.md, a stub solution.py and a script running the PUBLIC examples; hidden tests
decide "resolved". Only problems inside the date window in tasks/livecodebench/window.yaml.
"""

from __future__ import annotations

from harness_lab.tasks import Task


def load_problems() -> list[Task]:
    raise NotImplementedError(
        "LiveCodeBench adapter not written yet; see src/harness_lab/tasks/livecodebench.py "
        "and the open questions in docs/adr/0001-repository-structure.md"
    )
