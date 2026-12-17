# Coding-agent harness engineering (Project C)

How much does the **harness** around a coding agent (its prompts, tools, step budget, memory and
planning) change its results when the **model stays the same**? We start from
[mini-swe-agent](https://github.com/SWE-agent/mini-swe-agent), build variants that each change
one thing, and run them all on the same tasks with free models.

Why the repo looks like this: [docs/adr/0001-repository-structure.md](docs/adr/0001-repository-structure.md).
We're on the **no-Docker track**: hand-made fixtures plus date-windowed LiveCodeBench.

## Setup (once)

Needs [uv](https://docs.astral.sh/uv/) (`brew install uv`), git, and optionally
[Ollama](https://ollama.com) with a local model for free debugging.

```bash
make setup        # .venv (our code) + .task-env (Python/pytest the agent uses) + .env from template
# then put your keys in .env
make test         # everything runs against a fake model: no network, no quota
make validate-fixtures
```

## Running

```bash
make smoke                                   # 1 fixture, local Ollama model, scratch output
make smoke HARNESS=planning                  # same, another harness variant
make run MODEL=nemotron-ultra HARNESS=baseline RUN=1     # a real run (append-only results)
make reproduce                               # tables and charts from results/, zero API calls
```

Or directly: `uv run hl-run --help`.

A run is **model config × harness config × task set × run number** and writes:

```
results/<date>_<model>_<harness>_<tasks>_run<k>/
├── meta.json          git commit, versions, exact model ID, full harness config, task ids
├── results.jsonl      one row per task: resolved, failure_label, steps, tokens, API calls, wall-clock
└── trajectories/      the full conversation per task, gzipped
```

## Where things are

| Path | What |
|---|---|
| `configs/models/` | one file per model: exact ID, which `.env` variables hold URL and key, rate limit |
| `configs/harness/` | `baseline.yaml` + one file per ablation, each changing ONE setting via `extends:` |
| `src/harness_lab/model.py` | every model call: disk cache (key includes run number), throttling, retries, token/latency log |
| `src/harness_lab/workspace.py` | per-task temp folder, scrubbed environment, command blocklist, `git diff` patch |
| `src/harness_lab/agents/` | agent variants config can't express (`planning.py`, `compaction.py`, `scratchpad.py`) |
| `src/harness_lab/tools/` | ablation C's `search` / `view` / `edit` scripts + their prompt help |
| `src/harness_lab/evaluate.py` | hidden tests on a copy of the agent's final repo |
| `src/harness_lab/taxonomy.py` | first-pass automatic failure labels |
| `src/harness_lab/run.py` | the runner (`hl-run`) |
| `tasks/fixtures/` | our hand-made tasks; format and checklist in its README |
| `tasks/livecodebench/` | date window + frozen problem id list; data via `uv run python scripts/livecodebench.py fetch` |
| `analysis/summarize.py` | resolve rates with 95% bootstrap CIs, cost, failure mix |
| `analysis/compare.py` | paired comparisons vs. the baseline, API-failure labels, cost per configuration |
| `analysis/plots.py` | the four charts in `analysis/out/` (resolve rates, paired differences, failures, format errors) |
| `analysis/out/` | generated tables (`configs.csv`, `paired.csv`, `failures.csv`, `analysis.md`) and charts |
| `results/` | every run: metadata, one row per task, full trajectories |
| `docs/` | ADR, experiment runbook, error analysis, team notes |

## Harness variants (each changes ONE thing vs. `baseline`)

| Config | Dimension | What changes |
|---|---|---|
| `baseline` | | mini-swe-agent text-based, bash only, full history, 30 steps |
| `planning` | A: planning prompt | one plan-only model call before the first command (counts as a step) |
| `budget-15`, `budget-60` | B: step budget | `step_limit` 15 / 60 |
| `tools` | C: tool set | `search`, `view`, `edit` CLI tools on PATH + described in the prompt; `edit` is all-or-nothing and rejects edits that break Python syntax |
| `compact-summary` | D: context management | past ~24k chars, older steps are replaced by a model-written summary (extra call, not a step) |
| `compact-mask` | D: context management | past ~24k chars, older command outputs become a one-line placeholder (no extra call) |
| `scratchpad` | stretch goal: memory | a notes file outside the repo (`~/NOTES.md`), shown after every command; the first command must write a plan, and the harness reminds the model when the notes are empty or stale |

## Results

Models: `nvidia/nemotron-3.5-lightning-30b-a3b` (all harnesses) and `nvidia/nemotron-3-ultra-550b-a55b`
(baseline only), via build.nvidia.com, temperature 0. One run per configuration on 20 fixtures + 60
LiveCodeBench problems. Ultra solved 91% on the baseline, too close to the ceiling for the ablations
to show an effect, so the ablations ran on Lightning.

| Configuration | Fixtures | LiveCodeBench | Paired vs. Lightning baseline, clean (95% CI) |
|---|---|---|---|
| Lightning `baseline` | 17/20 | 49/60 | |
| `budget-15` | 14/20 | 51/60 | +0.0 pp [−7.2, +7.2] |
| `budget-60` | 17/20 | 50/60 | +4.5 pp [0.0, +10.4] |
| `planning` | 19/20 | 52/60 | +4.2 pp [−2.8, +11.3] |
| `tools` | 18/20 | 47/60 | −5.6 pp [−15.3, +4.2] |
| `compact-summary`* | 19/20 | 54/60 | +4.3 pp [−2.9, +11.4] |
| `compact-mask`* | 17/20 | 56/60 | +5.7 pp [−1.4, +14.3] |
| `scratchpad`† | 18/20 | 42/60 | −9.9 pp [−22.5, +2.8] |
| Ultra `baseline` | 19/20 | 54/60 | +4.2 pp [−2.8, +11.1] |

"Clean" leaves out tasks where either run hit a rate-limit error, an API timeout or the 20-minute
time limit (infrastructure, not the harness). \* Compaction triggered on at most 3 of 80 tasks, so
these two runs are effectively reruns of the baseline: they show that a rerun alone moves about 18%
of tasks. † Stretch goal, run after the main experiments.

Main findings: no harness change is clearly better or worse than the baseline at this sample size
(every pooled CI includes 0). About half of all failures were infrastructure (API errors and
time-limit stops from very long reasoning calls). The most common failure caused by the model was
badly formatted answers, and both prompt-heavy variants (`tools`, `scratchpad`) made it worse. Full
tables: [analysis/out/analysis.md](analysis/out/analysis.md); error analysis:
[docs/error-analysis.md](docs/error-analysis.md).

## Reproducing

- `make reproduce` rebuilds every table and chart in `analysis/out/` from the committed `results/`,
  with no API calls.
- Each run's `meta.json` records the commit it ran on: `e2d5fc2` (tag `exp-v1`) for the main
  experiments, `0e50c37` for `scratchpad`. Most runs are marked `"dirty": true` because of
  uncommitted notes and docs in the working tree at the time; the code was the tagged commit.
- Re-running the agents themselves needs an NVIDIA API key in `.env` and gives somewhat different
  results: the API is not deterministic even at temperature 0. The model-call cache (`cache/`) is
  not shared; every model response is also stored in the trajectories.

## Stretch goals and future work

- Done: persistent scratchpad memory (`scratchpad`). Merely offering the notes did not work (in a
  pilot, Lightning never wrote any), so using them is mandatory; it then hurt on LiveCodeBench
  through format errors. Next: let the harness keep the notes with a separate model call.
- Not done: a planner–executor split (our `planning` variant is a single planning call), a
  Terminal-Bench subset via Harbor (needs Docker), and a comparison with OpenHands at matched cost.
- More runs per configuration (≥ 3) and tasks large enough to make compaction trigger.

## Rules (from the course guideline and the ADR)

- No keys, URLs or model IDs in code: `configs/models/` + `.env` (never committed).
- Every model call is cached; re-running analysis never queries the API.
- Results folders are append-only; never edit or overwrite one.
- Debug with the local Ollama model, not the free API quota.
- Each harness variant changes exactly one thing relative to `baseline.yaml`.
