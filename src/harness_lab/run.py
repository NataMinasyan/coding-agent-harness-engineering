"""Run one experiment: model config x harness config x task set x run number.

    hl-run --model configs/models/local-ollama.yaml --harness configs/harness/baseline.yaml \
           --tasks fixtures --run 1 [--limit N] [--task-ids fx001 fx002] [--workers 2]

Writes results/<date>_<model>_<harness>_<tasks>_run<k>/ with meta.json, results.jsonl (one row
per task) and trajectories/<task>.json.gz. Results folders are append-only: an existing folder is
refused unless --resume (skip finished tasks). --smoke writes to results/_smoke/ (gitignored,
overwritten) for quick checks.
"""

from __future__ import annotations

import argparse
import gzip
import json
import platform
import shutil
import subprocess
import sys
import threading
import time
import traceback
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timezone
from importlib.metadata import version
from pathlib import Path

from harness_lab import REPO_ROOT
from harness_lab.agents import get_agent_class
from harness_lab.config import HarnessSpec, ModelSpec, load_harness, load_model
from harness_lab.evaluate import evaluate
from harness_lab.model import CachedModel
from harness_lab.tasks import TASK_SETS, Task, load_tasks
from harness_lab.taxonomy import label
from harness_lab.tools import install_tools
from harness_lab.workspace import Workspace, WorkspaceEnvironment

RESULTS_DIR = REPO_ROOT / "results"


def git_state() -> dict:
    def g(*a):
        r = subprocess.run(["git", *a], cwd=REPO_ROOT, capture_output=True, text=True)
        return r.stdout.strip() if r.returncode == 0 else None
    return {"commit": g("rev-parse", "HEAD"), "dirty": bool(g("status", "--porcelain"))}


def run_task(task: Task, model_spec: ModelSpec, harness: HarnessSpec, run_id: int,
             cache_dir: Path, traj_dir: Path, keep_workspace: bool = False) -> dict:
    ws = Workspace.create(task)
    started = time.perf_counter()
    model = CachedModel(
        model_name=model_spec.model_name,
        model_kwargs=model_spec.model_kwargs,
        requests_per_minute=model_spec.requests_per_minute,
        run_id=run_id,
        cache_dir=cache_dir,
        secrets=model_spec.secrets,
        **harness.model,
    )
    env = WorkspaceEnvironment(cwd=str(ws.repo), env=ws.env(), **harness.environment)
    agent = get_agent_class(harness.agent_class)(model, env, **harness.agent)
    error = None
    try:
        tools_help = install_tools(harness.tools, ws.bin)
        info = agent.run(task.problem_statement, tools_help=tools_help)
        exit_status = info.get("exit_status", "")
    except Exception as e:  # keep going: one broken task must not kill a whole run
        exit_status, error = type(e).__name__, traceback.format_exc()
    wall = time.perf_counter() - started

    patch, changed = ws.diff()
    try:
        ev = evaluate(task, ws.repo)
    except Exception as e:
        from harness_lab.evaluate import EvalResult
        ev = EvalResult(resolved=False, error=f"evaluator failed: {e!r}")

    row = {
        "task_id": task.task_id,
        "task_set": task.task_set,
        "model": model_spec.name,
        "harness": harness.name,
        "run": run_id,
        "resolved": ev.resolved,
        "exit_status": exit_status,
        "failure_label": label(
            resolved=ev.resolved, exit_status=exit_status, messages=agent.messages,
            changed_files=changed, pass_to_pass=ev.pass_to_pass,
            reference_files=list(task.meta.get("files_touched") or []),
        ),
        "steps": agent.n_calls,
        **model.stats(),
        "wall_clock_s": round(wall, 3),
        "changed_files": changed,
        "fail_to_pass": ev.fail_to_pass,
        "pass_to_pass": ev.pass_to_pass,
        "eval_error": ev.error,
        "run_error": error,
        "finished_at": datetime.now(timezone.utc).isoformat(),
    }
    traj = agent.serialize({"info": {"harness_lab": {"row": row, "patch": patch}}})
    with gzip.open(traj_dir / f"{task.task_id}.json.gz", "wt") as f:
        json.dump(traj, f, default=str)

    if keep_workspace:
        print(f"  workspace kept: {ws.root}")
    else:
        ws.cleanup()
    return row


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--model", required=True, help="configs/models/<name>.yaml")
    p.add_argument("--harness", required=True, help="configs/harness/<name>.yaml")
    p.add_argument("--tasks", required=True, choices=TASK_SETS)
    p.add_argument("--run", type=int, default=1, help="run number (part of the cache key)")
    p.add_argument("--task-ids", nargs="*", help="only these tasks")
    p.add_argument("--limit", type=int, help="only the first N tasks")
    p.add_argument("--workers", type=int, default=1, help="tasks in parallel (keep low on free tiers)")
    p.add_argument("--resume", action="store_true", help="continue an existing results folder")
    p.add_argument("--smoke", action="store_true", help="write to results/_smoke/ (scratch)")
    p.add_argument("--include-examples", action="store_true", help="also run example fixtures (fx000...)")
    p.add_argument("--keep-workspaces", action="store_true", help="don't delete task folders (debugging)")
    p.add_argument("--cache-dir", type=Path, default=REPO_ROOT / "cache")
    p.add_argument("--results-dir", type=Path, default=RESULTS_DIR)
    a = p.parse_args(argv)

    model_spec, harness = load_model(a.model), load_harness(a.harness)
    tasks = load_tasks(a.tasks, a.task_ids, include_examples=a.include_examples)[: a.limit]
    if not tasks:
        print("no tasks selected", file=sys.stderr)
        return 1

    name = f"{date.today().isoformat()}_{model_spec.name}_{harness.name}_{a.tasks}_run{a.run}"
    out = a.results_dir / "_smoke" / name if a.smoke else a.results_dir / name
    if a.smoke and out.exists():
        shutil.rmtree(out)
    if out.exists() and not a.resume:
        print(f"{out} exists. Results are append-only: use --resume, or a new --run number.", file=sys.stderr)
        return 1
    traj_dir = out / "trajectories"
    traj_dir.mkdir(parents=True, exist_ok=True)

    results_file = out / "results.jsonl"
    done = set()
    if results_file.exists():
        done = {json.loads(line)["task_id"] for line in results_file.read_text().splitlines() if line.strip()}
    todo = [t for t in tasks if t.task_id not in done]

    meta_file = out / "meta.json"
    if not meta_file.exists():
        meta_file.write_text(json.dumps({
            "started_at": datetime.now(timezone.utc).isoformat(),
            "argv": sys.argv,
            "git": git_state(),
            "versions": {
                "python": platform.python_version(),
                "mini-swe-agent": version("mini-swe-agent"),
                "litellm": version("litellm"),
            },
            "model": model_spec.public(),
            "harness": harness.resolved,
            "task_set": a.tasks,
            "task_ids": [t.task_id for t in tasks],
            "run": a.run,
        }, indent=2, default=str))

    print(f"{len(todo)} task(s) to run ({len(done)} already done) -> {out}")
    lock = threading.Lock()

    def one(task: Task) -> dict:
        row = run_task(task, model_spec, harness, a.run, a.cache_dir, traj_dir, a.keep_workspaces)
        with lock, results_file.open("a") as f:
            f.write(json.dumps(row) + "\n")
        mark = "PASS" if row["resolved"] else "fail"
        print(f"  [{mark}] {task.task_id}: {row['failure_label']}, {row['steps']} steps, "
              f"{row['api_calls']} API calls, {row['wall_clock_s']:.0f}s")
        return row

    with ThreadPoolExecutor(max_workers=max(1, a.workers)) as pool:
        rows = list(pool.map(one, todo))
    if rows:
        print(f"resolved {sum(r['resolved'] for r in rows)}/{len(rows)} in this session")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
