"""Summarize every committed run in results/ (no API calls; this is `make reproduce`).

One row per (task set, model, harness): resolve rate with a 95% bootstrap CI, runs, and mean
steps / tokens / wall-clock per task, plus the failure-label mix. The bootstrap resamples TASKS
(each task's resolve rate averaged over its runs), because tasks are the unit we sampled.
Writes analysis/out/summary.csv and prints a Markdown table.
"""

from __future__ import annotations

import csv
import json
import random
import statistics
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
OUT = ROOT / "analysis" / "out"
N_BOOT = 10_000
SEED = 0


def load_rows() -> list[dict]:
    rows = []
    for f in sorted(RESULTS.glob("*/results.jsonl")):  # skips results/_smoke/
        rows += [json.loads(line) for line in f.read_text().splitlines() if line.strip()]
    return rows


def bootstrap_ci(values: list[float], rng: random.Random) -> tuple[float, float]:
    if len(values) < 2:
        return (float("nan"), float("nan"))
    means = sorted(statistics.fmean(rng.choices(values, k=len(values))) for _ in range(N_BOOT))
    return means[int(0.025 * N_BOOT)], means[int(0.975 * N_BOOT) - 1]


def summarize(rows: list[dict]) -> list[dict]:
    groups: dict[tuple, list[dict]] = defaultdict(list)
    for r in rows:
        groups[(r["task_set"], r["model"], r["harness"])].append(r)
    rng = random.Random(SEED)
    table = []
    for (task_set, model, harness), rs in sorted(groups.items()):
        per_task: dict[str, list[float]] = defaultdict(list)
        for r in rs:
            per_task[r["task_id"]].append(float(r["resolved"]))
        task_rates = [statistics.fmean(v) for v in per_task.values()]
        lo, hi = bootstrap_ci(task_rates, rng)
        labels = Counter(r["failure_label"] for r in rs)
        table.append({
            "task_set": task_set, "model": model, "harness": harness,
            "tasks": len(per_task), "runs": len({r["run"] for r in rs}),
            "resolve_rate": round(statistics.fmean(task_rates), 3),
            "ci95_low": round(lo, 3), "ci95_high": round(hi, 3),
            "mean_steps": round(statistics.fmean(r["steps"] for r in rs), 1),
            "mean_tokens": round(statistics.fmean(r["prompt_tokens"] + r["completion_tokens"] for r in rs)),
            "mean_wall_s": round(statistics.fmean(r["wall_clock_s"] for r in rs), 1),
            "api_calls": sum(r["api_calls"] for r in rs),
            "failure_labels": "; ".join(f"{k}={v}" for k, v in labels.most_common()),
        })
    return table


def main() -> int:
    rows = load_rows()
    if not rows:
        print("No results yet (results/*/results.jsonl). Nothing to summarize.")
        return 0
    table = summarize(rows)
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / "summary.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(table[0]))
        w.writeheader()
        w.writerows(table)
    cols = ["task_set", "model", "harness", "tasks", "runs", "resolve_rate", "ci95_low", "ci95_high",
            "mean_steps", "mean_tokens", "mean_wall_s"]
    print("| " + " | ".join(cols) + " |")
    print("|" + "---|" * len(cols))
    for t in table:
        print("| " + " | ".join(str(t[c]) for c in cols) + " |")
    print(f"\nWrote {OUT.relative_to(ROOT)}/summary.csv")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
