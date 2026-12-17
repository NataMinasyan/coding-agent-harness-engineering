"""Charts for the report and slides, from the same data as compare.py (no API calls).

Writes analysis/out/fig_resolve_rates.png, fig_paired_diff.png, fig_failures.png,
fig_format_errors.png.
"""

from __future__ import annotations

import random

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from compare import (  # noqa: E402
    BASELINE, OUT, SEED, TASK_SETS, clean_label, config_table, load_runs, paired_table,
)

# Reference palette (dataviz skill): categorical slots in fixed order, text inks, grid.
SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
TEXT, TEXT_2, GRID, SURFACE = "#191919", "#666666", "#e5e5e5", "#ffffff"
INFRA = {"api_error": "#7a7a7a", "time_limit": "#bdbdbd"}  # context, not identity: grays
AGENT_FAILURES = ["format_errors", "budget_exhausted", "loop", "wrong_edit", "no_edit"]

HARNESS_ORDER = ["baseline", "budget-15", "budget-60", "planning", "tools", "compact-summary",
                 "compact-mask", "scratchpad"]
NOTES = {"compact-summary": "compact-summary*", "compact-mask": "compact-mask*",
         "scratchpad": "scratchpad\u2020"}
FOOTNOTE = ("* compaction triggered on at most 3 of 80 tasks, so these runs are effectively "
            "reruns of the baseline.\n\u2020 stretch goal, run after the main experiments")
TASK_SET_TITLE = {"fixtures": "Fixtures (20 tasks)", "livecodebench": "LiveCodeBench (60 tasks)"}

plt.rcParams.update({
    "font.size": 11, "axes.edgecolor": GRID, "axes.labelcolor": TEXT_2, "xtick.color": TEXT_2,
    "ytick.color": TEXT, "axes.spines.top": False, "axes.spines.right": False,
    "axes.spines.left": False, "figure.facecolor": SURFACE, "axes.facecolor": SURFACE,
    "savefig.dpi": 200, "savefig.bbox": "tight",
})


def _configs():
    """(model, harness, label) in display order: Lightning harnesses, then Ultra's baseline."""
    out = [("nemotron-lightning", h, NOTES.get(h, h)) for h in HARNESS_ORDER]
    return out + [("nemotron-ultra", BASELINE, "Ultra baseline")]


def fig_resolve_rates(configs: list[dict]) -> None:
    rows = {(c["task_set"], c["model"], c["harness"]): c for c in configs}
    order = _configs()
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.6), sharey=True)
    for ax, ts in zip(axes, TASK_SETS):
        for y, (m, h, _) in enumerate(order):
            c = rows.get((ts, m, h))
            if not c:
                continue
            is_ref = h == BASELINE and m == "nemotron-lightning"
            color = SERIES[0] if is_ref else ("#9c9c9c" if m == "nemotron-ultra" else SERIES[0])
            alpha = 1.0 if is_ref or m == "nemotron-ultra" else 0.55
            for key, marker, size in (("raw", "o", 8), ("clean", "D", 6)):
                v = c[f"{key}_rate"]
                if key == "raw":
                    ax.hlines(y, c["raw_ci95_low"] * 100, c["raw_ci95_high"] * 100, color=color,
                              alpha=alpha, lw=2)
                    ax.plot(v * 100, y, marker, color=color, ms=size, alpha=alpha, zorder=3)
                else:
                    ax.plot(v * 100, y, marker, mfc=SURFACE, mec=color, mew=2, ms=size,
                            alpha=alpha, zorder=4)
            ax.text(104, y, f"{c['raw_rate'] * 100:.0f}%", va="center", fontsize=9, color=TEXT_2)
        base = rows[(ts, "nemotron-lightning", BASELINE)]["raw_rate"] * 100
        ax.axvline(base, color=SERIES[0], lw=1, ls=":", alpha=0.7)
        ax.set_title(TASK_SET_TITLE[ts], loc="left", fontsize=12, color=TEXT)
        ax.set_xlim(45, 110)
        ax.set_xticks(range(50, 101, 10))
        ax.set_xlabel("resolve rate (%)")
        ax.grid(axis="x", color=GRID, lw=0.8)
        ax.tick_params(axis="y", length=0)
    axes[0].set_yticks(range(len(order)), [lbl for _, _, lbl in order])
    axes[0].invert_yaxis()
    handles = [
        plt.Line2D([], [], marker="o", color=SERIES[0], lw=2, ms=8,
                   label="all tasks, with 95% bootstrap CI"),
        plt.Line2D([], [], marker="D", ls="", mfc=SURFACE, mec=SERIES[0], mew=2, ms=6,
                   label="clean: API errors and time-limit stops left out"),
    ]
    fig.legend(handles=handles, loc="upper center", ncol=2, frameon=False,
               bbox_to_anchor=(0.5, 1.06))
    fig.text(0.0, -0.08, "Model: Nemotron 3.5 Lightning unless marked Ultra. Dotted line: "
             "Lightning baseline. " + FOOTNOTE, fontsize=8.5, color=TEXT_2)
    fig.savefig(OUT / "fig_resolve_rates.png")
    plt.close(fig)


def fig_paired_diff(pairs: list[dict]) -> None:
    rows = {(p["model"], p["harness"], p["tasks"]): p for p in pairs if p["task_set"] == "all"}
    order = [(m, h, lbl) for m, h, lbl in _configs() if h != BASELINE]
    order.append(("nemotron-ultra vs nemotron-lightning", BASELINE, "Ultra vs Lightning"))
    fig, ax = plt.subplots(figsize=(9, 4.8))
    for y, (m, h, _) in enumerate(order):
        for k, (scope, color, dy) in enumerate((("all", SERIES[0], -0.14), ("clean", SERIES[1], 0.14))):
            p = rows[(m, h, scope)]
            ax.hlines(y + dy, p["ci95_low"] * 100, p["ci95_high"] * 100, color=color, lw=2)
            ax.plot(p["diff"] * 100, y + dy, "o", color=color, ms=8, zorder=3,
                    mec=SURFACE, mew=2)
        pc = rows[(m, h, "clean")]
        ax.text(21.5, y, f"{pc['wins']} won / {pc['losses']} lost", va="center", fontsize=9,
                color=TEXT_2)
    ax.axvline(0, color=TEXT_2, lw=1)
    ax.set_yticks(range(len(order)), [lbl for _, _, lbl in order])
    ax.invert_yaxis()
    ax.set_xlim(-26, 21)
    ax.set_xlabel("difference from the Lightning baseline, percentage points (95% CI)")
    ax.grid(axis="x", color=GRID, lw=0.8)
    ax.tick_params(axis="y", length=0)
    ax.set_title("Same 80 tasks, paired: no harness change is clearly better or worse",
                 loc="left", fontsize=12, color=TEXT)
    handles = [plt.Line2D([], [], marker="o", color=SERIES[0], lw=2, ms=8, label="all tasks"),
               plt.Line2D([], [], marker="o", color=SERIES[1], lw=2, ms=8,
                          label="clean (tasks with API errors / time-limit stops left out)")]
    ax.legend(handles=handles, loc="upper center", ncol=2, frameon=False, fontsize=9,
              bbox_to_anchor=(0.45, -0.13))
    fig.text(0.0, -0.14, "Right: tasks the harness solved that the baseline did not, and the "
             "reverse (clean set).\n" + FOOTNOTE, fontsize=8.5, color=TEXT_2)
    fig.savefig(OUT / "fig_paired_diff.png")
    plt.close(fig)


def fig_failures(runs) -> None:
    order = _configs()
    cats = list(INFRA) + AGENT_FAILURES
    colors = list(INFRA.values()) + SERIES[: len(AGENT_FAILURES)]
    names = {"api_error": "API error", "time_limit": "time limit (long model calls)",
             "format_errors": "format errors", "budget_exhausted": "step limit",
             "loop": "loop", "wrong_edit": "wrong edit", "no_edit": "no edit"}
    fig, ax = plt.subplots(figsize=(9, 4.8))
    for y, (m, h, _) in enumerate(order):
        counts = {c: 0 for c in cats}
        for ts in TASK_SETS:
            for r in runs.get((ts, m, h), {}).values():
                lab = clean_label(r)
                if lab != "resolved":
                    counts[lab] = counts.get(lab, 0) + 1
        left = 0
        for c, col in zip(cats, colors):
            if counts[c]:
                ax.barh(y, counts[c], left=left, color=col, height=0.62, edgecolor=SURFACE, lw=2)
                left += counts[c]
        ax.text(left + 0.3, y, str(left), va="center", fontsize=9, color=TEXT_2)
    ax.set_yticks(range(len(order)), [lbl for _, _, lbl in order])
    ax.invert_yaxis()
    ax.set_xlabel("failed tasks out of 80 (fixtures + LiveCodeBench)")
    ax.grid(axis="x", color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(axis="y", length=0)
    ax.set_title("Failures: about half are the API or the time limit, not the agent",
                 loc="left", fontsize=12, color=TEXT)
    handles = [plt.Rectangle((0, 0), 1, 1, color=col, label=names[c]) for c, col in zip(cats, colors)]
    ax.legend(handles=handles, loc="center left", bbox_to_anchor=(1.02, 0.5), frameon=False,
              fontsize=9)
    fig.text(0.0, -0.06, FOOTNOTE, fontsize=8.5, color=TEXT_2)
    fig.savefig(OUT / "fig_failures.png")
    plt.close(fig)


def fig_format_errors(runs) -> None:
    """Tasks (out of 80) with at least one answer rejected as badly formatted."""
    order = _configs()
    fig, ax = plt.subplots(figsize=(9, 4.8))
    for y, (m, h, _) in enumerate(order):
        rows = [r for ts in TASK_SETS for r in runs.get((ts, m, h), {}).values()]
        n = sum(1 for r in rows if (r.get("format_errors") or 0) > 0)
        color = "#9c9c9c" if m == "nemotron-ultra" else SERIES[0]
        ax.barh(y, n, color=color, height=0.62)
        ax.text(n + 0.8, y, str(n), va="center", fontsize=9, color=TEXT_2)
    ax.set_yticks(range(len(order)), [lbl for _, _, lbl in order])
    ax.invert_yaxis()
    ax.set_xlim(0, 80)
    ax.set_xlabel("tasks with at least one badly formatted answer, out of 80")
    ax.grid(axis="x", color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(axis="y", length=0)
    ax.set_title("Format errors: tools and scratchpad raise them, a planning step lowers them",
                 loc="left", fontsize=12, color=TEXT)
    fig.text(0.0, -0.11, "A rejected answer has no bash block or several; the agent usually "
             "recovers, and a task fails only after 3 in a row.\n" + FOOTNOTE,
             fontsize=8.5, color=TEXT_2)
    fig.savefig(OUT / "fig_format_errors.png")
    plt.close(fig)


def main() -> int:
    runs = load_runs()
    rng = random.Random(SEED)
    OUT.mkdir(parents=True, exist_ok=True)
    fig_resolve_rates(config_table(runs, rng))
    fig_paired_diff(paired_table(runs, rng))
    fig_failures(runs)
    fig_format_errors(runs)
    print(f"Wrote {OUT.name}/fig_resolve_rates.png, fig_paired_diff.png, fig_failures.png, "
          "fig_format_errors.png")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
