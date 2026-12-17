"""Compare every harness against its baseline, separating API failures from agent failures.

Run after the experiments (no API calls): `make reproduce`. Reads results/*/results.jsonl and,
for compaction runs, the trajectories (to see whether compaction ever triggered).

Why this exists, beyond summarize.py:

1. Some failures are the API's, not the agent's. The taxonomy in harness_lab/taxonomy.py ran
   during the experiments and labels them `crashed`, `budget_exhausted` or `loop`. Here they get
   their own labels, from the exit status:
     api_error   RateLimitError, or Timeout (every retry of a 300 s request timed out)
     time_limit  TimeExceeded: the 20-minute task limit ran out, almost always because single
                 model calls took minutes (long reasoning) or timed out and were retried
   A "clean" resolve rate leaves those tasks out.

2. Per-configuration CIs overlap, so harnesses are compared PAIRED: on the same tasks, the
   difference from the baseline with a 95% bootstrap CI over tasks (stratified by task set).
   Clean comparisons use only tasks where neither run hit an api_error or time_limit.

3. Context for reading the numbers: the share of model calls answered from the disk cache (a
   cache hit costs no wall-clock time, so it also protects a task from the time limit), and for
   compaction harnesses, how many tasks compaction triggered on at all.

Writes analysis/out/{configs,paired,failures}.csv and analysis/out/analysis.md.
"""

from __future__ import annotations

import csv
import gzip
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
BASELINE = "baseline"
TASK_SETS = ("fixtures", "livecodebench")

API_ERROR_EXITS = {"RateLimitError", "Timeout"}
TIME_LIMIT_EXITS = {"TimeExceeded"}
INFRA_LABELS = ("api_error", "time_limit")
CLEAN_LABEL_ORDER = ("resolved", "api_error", "time_limit", "format_errors", "budget_exhausted",
                     "loop", "wrong_edit", "wrong_file", "broken_tests", "no_edit", "crashed")


# --- labels ---------------------------------------------------------------------------------
def clean_label(row: dict) -> str:
    """The taxonomy label, except that API failures and time-limit stops get their own label."""
    if row["resolved"]:
        return "resolved"
    if row["exit_status"] in API_ERROR_EXITS:
        return "api_error"
    if row["exit_status"] in TIME_LIMIT_EXITS:
        return "time_limit"
    return row["failure_label"]


def is_infra(row: dict) -> bool:
    return clean_label(row) in INFRA_LABELS


# --- loading --------------------------------------------------------------------------------
def load_runs(results_dir: Path = RESULTS) -> dict[tuple, dict[str, dict]]:
    """{(task_set, model, harness): {task_id: row}} for run 1 (the only run per configuration).

    Each row also gets, from its trajectory:
      compaction_triggered  True/False for compaction harnesses, else None
      format_errors         how many answers the harness rejected as badly formatted (None if
                            the trajectory is missing)
    """
    runs: dict[tuple, dict[str, dict]] = defaultdict(dict)
    for f in sorted(results_dir.glob("*/results.jsonl")):  # skips results/_smoke/
        for line in f.read_text().splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            row["compaction_triggered"], row["format_errors"] = _trajectory_facts(f.parent, row["task_id"])
            runs[(row["task_set"], row["model"], row["harness"])][row["task_id"]] = row
    return dict(runs)


FORMAT_ERROR_PREFIX = "Format error"  # start of format_error_template in configs/harness/baseline.yaml


def _trajectory_facts(run_dir: Path, task_id: str) -> tuple[bool | None, int | None]:
    path = run_dir / "trajectories" / f"{task_id}.json.gz"
    if not path.exists():
        return None, None
    with gzip.open(path) as f:
        traj = json.load(f)
    info = traj.get("info", {})
    compaction = bool(info["compaction"].get("events")) if "compaction" in info else None
    format_errors = sum(
        1 for m in traj.get("messages", [])
        if m.get("role") == "user" and str(m.get("content") or "").startswith(FORMAT_ERROR_PREFIX)
    )
    return compaction, format_errors


# --- statistics -----------------------------------------------------------------------------
def rate(rows: list[dict]) -> float:
    return statistics.fmean(float(r["resolved"]) for r in rows) if rows else float("nan")


def bootstrap_ci(values_by_stratum: dict[str, list[float]], rng: random.Random) -> tuple[float, float]:
    """95% CI of the mean over all values, resampling within each stratum (task set)."""
    strata = [v for v in values_by_stratum.values() if v]
    total = sum(len(v) for v in strata)
    if total < 2:
        return (float("nan"), float("nan"))
    means = []
    for _ in range(N_BOOT):
        s = sum(sum(rng.choices(v, k=len(v))) for v in strata)
        means.append(s / total)
    means.sort()
    return means[int(0.025 * N_BOOT)], means[int(0.975 * N_BOOT) - 1]


def paired(base: dict[str, dict], other: dict[str, dict], *, clean: bool,
           rng: random.Random) -> dict:
    """Paired difference other - base over shared tasks; stratified by task set."""
    diffs: dict[str, list[float]] = defaultdict(list)
    wins = losses = excluded = 0
    for tid in sorted(set(base) & set(other)):
        b, o = base[tid], other[tid]
        if clean and (is_infra(b) or is_infra(o)):
            excluded += 1
            continue
        d = float(o["resolved"]) - float(b["resolved"])
        diffs[b["task_set"]].append(d)
        wins += d > 0
        losses += d < 0
    n = sum(len(v) for v in diffs.values())
    mean = sum(sum(v) for v in diffs.values()) / n if n else float("nan")
    lo, hi = bootstrap_ci(diffs, rng)
    return {"n": n, "excluded": excluded, "diff": mean, "ci95_low": lo, "ci95_high": hi,
            "wins": wins, "losses": losses}


# --- tables ---------------------------------------------------------------------------------
def config_table(runs: dict[tuple, dict[str, dict]], rng: random.Random) -> list[dict]:
    table = []
    for (task_set, model, harness), by_task in sorted(runs.items()):
        rows = list(by_task.values())
        clean_rows = [r for r in rows if not is_infra(r)]
        labels = Counter(clean_label(r) for r in rows)
        calls = sum(r["model_calls"] for r in rows)
        compaction = [r["compaction_triggered"] for r in rows if r["compaction_triggered"] is not None]
        raw_lo, raw_hi = bootstrap_ci({task_set: [float(r["resolved"]) for r in rows]}, rng)
        cl_lo, cl_hi = bootstrap_ci({task_set: [float(r["resolved"]) for r in clean_rows]}, rng)
        table.append({
            "task_set": task_set, "model": model, "harness": harness, "tasks": len(rows),
            "resolved": sum(r["resolved"] for r in rows),
            "raw_rate": rate(rows), "raw_ci95_low": raw_lo, "raw_ci95_high": raw_hi,
            "api_error": labels["api_error"], "time_limit": labels["time_limit"],
            "clean_tasks": len(clean_rows), "clean_rate": rate(clean_rows),
            "clean_ci95_low": cl_lo, "clean_ci95_high": cl_hi,
            "mean_steps": statistics.fmean(r["steps"] for r in rows),
            "mean_tokens": statistics.fmean(r["prompt_tokens"] + r["completion_tokens"] for r in rows),
            "mean_completion_tokens": statistics.fmean(r["completion_tokens"] for r in rows),
            "model_calls": calls,
            "cache_hit_share": sum(r["cache_hits"] for r in rows) / calls if calls else 0.0,
            "mean_wall_s": statistics.fmean(r["wall_clock_s"] for r in rows),
            "compaction_triggered": sum(compaction) if compaction else "",
        })
    return table


def paired_table(runs: dict[tuple, dict[str, dict]], rng: random.Random) -> list[dict]:
    """Every non-baseline harness vs. the same model's baseline; plus each model's baseline vs.
    the other models' baselines. One row per task set and one pooled over both."""
    table = []
    models = sorted({m for (_, m, _) in runs})
    comparisons = []  # (label_model, label_harness, reference_key_fn, other_key_fn)
    for m in models:
        for h in sorted({h for (_, mm, h) in runs if mm == m and h != BASELINE}):
            comparisons.append((m, h, (m, BASELINE), (m, h)))
    for i, m1 in enumerate(models):
        for m2 in models[i + 1:]:
            comparisons.append((f"{m2} vs {m1}", BASELINE, (m1, BASELINE), (m2, BASELINE)))
    for model, harness, (bm, bh), (om, oh) in comparisons:
        for scope in (*TASK_SETS, "all"):
            sets = TASK_SETS if scope == "all" else (scope,)
            base = {t: r for s in sets for t, r in runs.get((s, bm, bh), {}).items()}
            other = {t: r for s in sets for t, r in runs.get((s, om, oh), {}).items()}
            if not base or not other:
                continue
            for clean in (False, True):
                p = paired(base, other, clean=clean, rng=rng)
                table.append({"model": model, "harness": harness, "task_set": scope,
                              "tasks": "clean" if clean else "all", **p})
    return table


def failure_table(runs: dict[tuple, dict[str, dict]]) -> list[dict]:
    table = []
    for (task_set, model, harness), by_task in sorted(runs.items()):
        c = Counter(clean_label(r) for r in by_task.values())
        table.append({"task_set": task_set, "model": model, "harness": harness,
                      **{lab: c[lab] for lab in CLEAN_LABEL_ORDER}})
    return table


# --- output ---------------------------------------------------------------------------------
def _fmt(v) -> str:
    if isinstance(v, float):
        return "" if v != v else f"{v:.3f}"
    return str(v)


def write_csv(path: Path, table: list[dict]) -> None:
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(table[0]))
        w.writeheader()
        w.writerows({k: _fmt(v) for k, v in row.items()} for row in table)


def md_table(table: list[dict], cols: list[str]) -> str:
    lines = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    lines += ["| " + " | ".join(_fmt(r[c]) for c in cols) + " |" for r in table]
    return "\n".join(lines)


def pct(x: float) -> str:
    return f"{100 * x:+.1f}" if x == x else ""


def main() -> int:
    runs = load_runs()
    if not runs:
        print("No results yet (results/*/results.jsonl). Nothing to analyse.")
        return 0
    rng = random.Random(SEED)
    configs = config_table(runs, rng)
    pairs = paired_table(runs, rng)
    failures = failure_table(runs)

    OUT.mkdir(parents=True, exist_ok=True)
    write_csv(OUT / "configs.csv", configs)
    write_csv(OUT / "paired.csv", pairs)
    write_csv(OUT / "failures.csv", failures)

    pooled = [p for p in pairs if p["task_set"] == "all"]
    for p in pooled:
        p["diff_pp"], p["ci_pp"] = pct(p["diff"]), f"[{pct(p['ci95_low'])}, {pct(p['ci95_high'])}]"
    md = [
        "# Analysis (generated by analysis/compare.py; do not edit by hand)",
        "",
        "Labels `api_error` (rate limit, or every retry timed out) and `time_limit` (20-minute task",
        "limit, driven by minutes-long model calls) are failures of the API or of the time budget,",
        "not of the agent's reasoning. *Clean* numbers leave those tasks out.",
        "",
        "## Resolve rate per configuration",
        "",
        md_table(configs, ["task_set", "model", "harness", "tasks", "raw_rate", "raw_ci95_low",
                           "raw_ci95_high", "api_error", "time_limit", "clean_tasks", "clean_rate",
                           "cache_hit_share", "compaction_triggered"]),
        "",
        "## Paired difference from the baseline, both task sets pooled (percentage points)",
        "",
        "`tasks=clean`: only tasks where neither run hit an api_error or time_limit.",
        "",
        md_table(pooled, ["model", "harness", "tasks", "n", "excluded", "diff_pp", "ci_pp", "wins",
                          "losses"]),
        "",
        "## Failure labels per configuration",
        "",
        md_table(failures, ["task_set", "model", "harness", *CLEAN_LABEL_ORDER]),
        "",
        "## Cost per configuration",
        "",
        "Wall-clock is distorted where `cache_hit_share` > 0: cached calls take no time.",
        "",
        md_table(configs, ["task_set", "model", "harness", "mean_steps", "mean_tokens",
                           "mean_completion_tokens", "model_calls", "mean_wall_s"]),
        "",
    ]
    (OUT / "analysis.md").write_text("\n".join(md))
    print("\n".join(md[6:]))
    print(f"Wrote {OUT.relative_to(ROOT)}/{{configs,paired,failures}}.csv and analysis.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
