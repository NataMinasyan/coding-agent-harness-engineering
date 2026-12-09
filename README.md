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
make reproduce                               # tables from results/, zero API calls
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
| `src/harness_lab/agents/` | agent variants config can't express (`planning.py`, `compaction.py`) |
| `src/harness_lab/tools/` | ablation C's `search` / `view` / `edit` scripts + their prompt help |
| `src/harness_lab/evaluate.py` | hidden tests on a copy of the agent's final repo |
| `src/harness_lab/taxonomy.py` | first-pass automatic failure labels |
| `src/harness_lab/run.py` | the runner (`hl-run`) |
| `tasks/fixtures/` | our hand-made tasks; format and checklist in its README |
| `tasks/livecodebench/` | date window + frozen problem id list; data via `uv run python scripts/livecodebench.py fetch` |
| `analysis/summarize.py` | resolve rates with 95% bootstrap CIs, cost, failure mix |

## Harness variants (each changes ONE thing vs. `baseline`)

| Config | Dimension | What changes |
|---|---|---|
| `baseline` | | mini-swe-agent text-based, bash only, full history, 30 steps |
| `planning` | A: planning prompt | one plan-only model call before the first command (counts as a step) |
| `budget-15`, `budget-60` | B: step budget | `step_limit` 15 / 60 |
| `tools` | C: tool set | `search`, `view`, `edit` CLI tools on PATH + described in the prompt; `edit` is all-or-nothing and rejects edits that break Python syntax |
| `compact-summary` | D: context management | past ~24k chars, older steps are replaced by a model-written summary (extra call, not a step) |
| `compact-mask` | D: context management | past ~24k chars, older command outputs become a one-line placeholder (no extra call) |

## Status

| Part | State |
|---|---|
| Runner, cache, workspace, evaluator, taxonomy, analysis | working, tested with a fake model |
| Baseline, budget-15, budget-60, planning harnesses | working |
| Ablation C `tools` (search/view/edit) | working, tested |
| Ablation D `compact-summary`, `compact-mask` (context management) | working, tested |
| Example fixture `fx000` | valid; excluded from experiments |
| Model IDs for Nemotron | pinned 2026-12-09 from the live catalog; free-tier access and rate limits **not yet checked with a key** |
| Fixtures | fx101–fx112 valid (12); fx001 on `fixtures-sona`; **TODO**: ≥ 20 total |
| LiveCodeBench adapter | working (own grader, no NeMo Gym); 60 problems frozen; **contamination caveat** in `tasks/livecodebench/window.yaml` |

## Rules (from the course guideline and the ADR)

- No keys, URLs or model IDs in code: `configs/models/` + `.env` (never committed).
- Every model call is cached; re-running analysis never queries the API.
- Results folders are append-only; never edit or overwrite one.
- Debug with the local Ollama model, not the free API quota.
- Each harness variant changes exactly one thing relative to `baseline.yaml`.
