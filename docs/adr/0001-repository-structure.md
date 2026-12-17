# ADR 0001: What this repository contains and how it is laid out

- **Status:** Proposed. Accept or change at the Day 2 decision meeting.
- **Date:** 2026-12-05
- **Deciders:** the whole team
- **Track:** no-Docker (decided by the team)

## Decision in one paragraph

This repository is our **experiment codebase**. The harness runs here on our own machines, and the only remote part is the model behind a free API. The repo holds our harness variants (as config files plus a little Python), the two task sets we test them on, the runner, the evaluator, and the analysis and report. We are on the **no-Docker track**, so the tasks are (1) date-windowed **LiveCodeBench** problems, referenced by ID, and (2) **at least 20 hand-made repository fixtures** that we write and keep in this repo. The agent's commands run in a throwaway folder on the laptop, not in a container.

## Context

### What the no-Docker track requires

From the guideline and the instructor's answers:
- Date-windowed LiveCodeBench problems, run through NeMo Gym.
- At least 20 hand-made coding tasks, each with tests.
- At least 2 free models, at least 3 harness changes, every variant run on the same tasks.
- Resolve rate, steps, tokens and wall-clock time per task.

We chose this track because none of us has a Windows or Linux machine for Docker, and the benchmark's x86 images run slowly on our Macs.

### The four parts of one experiment

Only one part is remote:

| Part | What it is | Where it runs | In this repo? |
|---|---|---|---|
| **Model** | The free model that reads the conversation and writes the next command | Remote: build.nvidia.com or OpenRouter API | Only its config (base URL, model ID). The key goes in `.env`. |
| **Harness** | mini-swe-agent plus our changes: prompts, tools, step limit, history handling, planning step | **Locally**, as a Python process | Yes. Our configs and code, with mini-swe-agent as a pinned dependency. |
| **Workspace** | The folder where the agent's bash commands run, holding a fresh copy of the task | Locally, in a temporary folder created per task and deleted afterwards | The fixtures and the LiveCodeBench ID list are. The workspaces are not. |
| **Evaluator** | Runs the hidden tests on the agent's final work and records "resolved" yes or no | Locally (fixtures) or through NeMo Gym's verifier (LiveCodeBench) | Yes |

The loop for one task:

```
our runner (local)
  └─ creates a fresh temp workspace and copies the task into it
  └─ runs the harness (local) ──┐
        │  sends the conversation          ┌───────────────────────────┐
        ├────────────────────────────────▶ │ model API (remote, free)  │
        │  ◀──── "run: grep -rn foo src/"  └───────────────────────────┘
        │  runs the command inside the workspace, sends back the output
        │  ... repeats until the agent submits or hits the step limit
  └─ evaluator: hidden tests on the final workspace → resolved yes/no
  └─ writes one row to results.jsonl + the full trajectory, deletes the workspace
```

## Options considered

### Option 1: the repo is just the mock tasks. Rejected.
The fixtures are inputs to the experiment, not the experiment. They get their own folder, `tasks/fixtures/`.

### Option 2: the repo is thin scripts that call a harness somewhere else. Rejected.
There is nowhere else: mini-swe-agent is a Python library we install and run locally. Our main work is building **variants** of it, which have to live somewhere versioned and reviewable.

### Option 3: the repo is the experiment codebase. Chosen.
Harness variants, task sets, runner, evaluator, results, analysis and report, all in one place, so that one command reproduces every table in the report.

### Sub-decision: fork mini-swe-agent or depend on it?
- **Chosen:** install it as a **pinned dependency** and extend it from our own package: our own config files and, where config isn't enough, subclasses of its agent or model classes.
- **Rejected:** copying its source into our repo. That mixes its code with ours and makes the change behind each variant hard to see.
- **Fallback:** if a change truly needs its internals (for example, history summarization), copy only that one file into `src/harness_lab/agents/` with a comment saying where it came from and at which version.
- **To verify on Day 1:** which settings its config files already expose (prompt templates, step limit, local environment). Anything already in config needs no code from us.

### Sub-decision: where the agent's commands run
Without Docker, the agent runs real bash commands on the laptop, using mini-swe-agent's local environment.
- **Chosen:** each task gets a **fresh temporary folder** containing a copy of the task, used as the working directory. A timeout applies to every command and the folder is deleted afterwards. The run never points at this repo or at the home directory.
- **Accepted risk:** a confused agent could still run a destructive command outside its folder. We keep runs on our own laptops with nothing private in reach, review trajectories during the Day 3 smoke run, and add a blocklist (e.g. `rm -rf /`, `sudo`, `git push`) if we see anything dangerous.
- **Implemented at setup:** the agent's shell gets a scrubbed environment. mini-swe-agent's local environment passes on *all* our environment variables by default, so one `env` command would have written our API keys into a committed trajectory. HOME and TMPDIR point inside the temp folder.
- **Optional hardening:** if Docker Desktop works on a Mac, a native ARM Python container gives real isolation with no x86 slowdown. That is a sandbox for our own tasks, not the Docker track.

### Sub-decision: one Python version for everything
NeMo Gym needs Python ≥ 3.13.14. **Chosen:** the whole repo uses one Python 3.13 environment managed by `uv`. **Verified at setup:** mini-swe-agent 2.4.6 installs and runs on Python 3.13.18. The agent itself gets a second, separate environment (`.task-env`, Python + pytest only), so a `pip install` by the agent can never break our own.

## The two task sets

### LiveCodeBench (public, referenced by ID)
- **Date window:** only problems released after both models' training cutoffs, to avoid contamination. Record the window and the cutoff dates in `tasks/livecodebench/window.yaml`.
- **Size:** at least 50 problems, frozen in `problem_ids.txt` on Day 3. Fewer makes the confidence intervals too wide to tell variants apart.
- **How the agent sees one:** the runner turns each problem into a workspace with `problem.md`, a stub `solution.py` and a script that runs the public examples. The agent writes and tests its solution with bash, and the hidden tests decide resolved.
- **Open (Day 1–2 spike):** how NeMo Gym's `livecodebench` environment exposes its verifier for a solution produced by an agent. **Fallback:** load the LiveCodeBench dataset directly and run its test cases with our own evaluator. This keeps NeMo Gym off the critical path.

### Hand-made fixtures (ours, stored in the repo)
These are the closest we get to "real GitHub issues", so they should look like them:
- **Several files per repo**, so "wrong file" is a possible failure.
- **The issue is written like a user report** (symptom, how to reproduce), not as instructions on where to fix it.
- **Two kinds of tests**, as in SWE-bench:
  - *fail-to-pass*: hidden tests that fail before the fix and pass after it. They define "resolved".
  - *pass-to-pass*: existing tests that must keep passing. They detect "broken tests".
- **Hidden tests stay hidden.** They are copied into the workspace only at evaluation time.
- **A reference patch** proves the tests are correct and records which files a correct fix touches.
- **A realistic source:** take a small, permissively licensed Python project and revert a real bug-fix commit, keeping its test as the hidden test. This gives a realistic bug, a known fix and a ready-made test. Public data only; record the source and licence of each fixture.
- **Mixed difficulty:** one-line fixes, multi-file fixes, and a few that need reading tests or docs first.
- **Validation:** `make validate-fixtures` checks for every fixture that the hidden tests fail on the original, pass with the reference patch, and that the pass-to-pass tests pass in both cases. A fixture that fails validation isn't used.

## The layout

```
coding-agent-harness-engineering/
├── README.md              how to install, configure .env, run, reproduce
├── AGENTS.md              instructions for coding agents working on THIS repo
├── pyproject.toml         dependencies, including mini-swe-agent pinned
├── uv.lock                exact versions of everything (committed)
├── .python-version        3.13.x
├── .env.example           names of the variables, no values (committed)
├── .env                   real API keys (NEVER committed; in .gitignore)
├── Makefile               make smoke / run / validate-fixtures / reproduce / test
│
├── configs/
│   ├── models/            one file per model: base URL, exact model ID, temperature
│   │   ├── nemotron-ultra.yaml
│   │   ├── nemotron-lightning.yaml
│   │   └── local-ollama.yaml        for debugging without spending quota
│   └── harness/           one file per harness variant = one ablation
│       ├── baseline.yaml
│       ├── planning.yaml            ablation A: planning step at the start
│       ├── budget-15.yaml           ablation B: step budget
│       ├── budget-60.yaml
│       └── tools.yaml               ablation C: structured search/view/edit tools
│
├── src/harness_lab/       our Python package
│   ├── model.py           wraps every model call: disk cache, retry with backoff,
│   │                      throttling, token and latency logging
│   ├── agents/            agent subclasses for variants that config can't express
│   ├── tools/             the search/view/edit scripts copied into each workspace
│   ├── tasks/             one adapter per task set, all returning the same Task object
│   │   ├── fixtures.py
│   │   └── livecodebench.py
│   ├── workspace.py       create temp folder, copy task, command timeout, cleanup
│   ├── run.py             tasks × model config × harness config × run number → results
│   ├── evaluate.py        fixtures: hidden + pass-to-pass tests;
│   │                      LiveCodeBench: NeMo Gym verifier (or our fallback)
│   └── taxonomy.py        automatic failure labels (loop, budget exhausted, ...)
│
├── tasks/
│   ├── livecodebench/
│   │   ├── window.yaml              date window, model cutoffs, filters
│   │   └── problem_ids.txt          frozen list, ≥50 problems (Day 3)
│   └── fixtures/                    ≥20, our own
│       └── fx001-csv-header-off-by-one/
│           ├── repo/                the buggy project as the agent sees it
│           ├── issue.md             the "GitHub issue" the agent receives
│           ├── hidden_tests/        fail-to-pass tests, copied in only at evaluation
│           ├── tests.yaml           fail-to-pass and pass-to-pass test commands
│           ├── reference.patch      a known correct fix
│           └── meta.yaml            source repo + commit, licence, difficulty, files touched
│
├── scripts/
│   └── validate_fixtures.py         used by make validate-fixtures
│
├── results/               one folder per run, committed (small, compressed)
│   └── 2026-12-10_nemotron-ultra_baseline_fixtures_run1/
│       ├── meta.json      date, git commit, model ID, harness config, task set, versions
│       ├── results.jsonl  one row per task: resolved, steps, tokens, seconds, exit reason
│       └── trajectories/  the full conversation per task (gzipped)
│
├── cache/                 model-call cache (gitignored; shared as a zip, see below)
├── analysis/              notebook(s) that read results/ and produce tables and plots
├── tests/                 unit tests for OUR code: cache, workspace, evaluator, taxonomy
├── docs/                  guideline, instructor Q&A, adr/
└── report/                report source and final figures
```

### Rules that follow from this layout

1. **An experiment is a combination, never a branch.** A run is `model config × harness config × task set × run number`. Each ablation is a new file in `configs/harness/`, so all variants exist side by side.
2. **One variant changes one thing.** Each harness config differs from `baseline.yaml` in exactly one setting.
3. **Both task sets go through the same runner.** Each adapter in `src/harness_lab/tasks/` returns the same `Task` object, so harness code never knows which set a task came from. We report results per task set and combined.
4. **No keys or endpoints in code.** The base URL, model ID and key come from `configs/models/` and `.env`.
5. **Every model call goes through `model.py`.** The cache key is a hash of model ID + messages + parameters + **run number**. Without the run number, runs 2 and 3 would be answered from the cache and be identical to run 1.
6. **Every task starts from a clean copy.** No task ever sees another task's leftovers or the fixture's hidden tests.
7. **Results are append-only.** We never overwrite a results folder. Each run records the date, git commit and exact versions in `meta.json`.
8. **Analysis reads only `results/`.** `make reproduce` rebuilds every table and figure from the committed results with no API calls. To re-run the agents themselves without spending quota, unzip the shared `cache/` archive first.

## Consequences

**What we get**
- No Docker, so the whole pipeline runs on our Macs.
- The fixtures are new, so models can't have seen them during training, a point for the report.
- We control the fixtures fully, so every failure category (wrong file, wrong edit, broken tests, budget exhausted, loops) can actually happen and be measured.
- Re-running the analysis is free and identical on any laptop. Debugging uses `local-ollama.yaml` and a few fixtures, so it costs no API quota.

**What it costs**
- Writing 20+ good fixtures is real work: about 2 per day per person from Day 1 to Day 4, plus validation. This is on the critical path.
- The agent runs commands on the host without container isolation (see the accepted risk above).
- LiveCodeBench problems are single-file programming tasks, not repository fixes, so the fixtures carry most of the "real repository" evidence. The report must say this in Limitations.
- The NeMo Gym integration is uncertain, so we keep a fallback evaluator.
- The cache is not in git; we share it as a zip so the Day 9 reproduction check works.

## Found while setting up the repo (2026-12-05)

- **mini-swe-agent reads a personal config file by default** (`~/Library/Application Support/mini-swe-agent/.env` on a Mac), which can hold keys and model defaults. `harness_lab` points it at a repo-local `.mswea/` folder instead, so every teammate's runs use the same settings.
- **Baseline uses mini-swe-agent's text-based mode.** Version 2 defaults to native tool calling. The text-based variant (the model writes one bash block per answer, as in `config/mini_textbased.yaml`) is sturdier with open models and matches "bash only". If the team wants native tool calling, that's another harness variant.
- **API keys are passed per call**, never stored in the model config that gets saved into trajectories.
- **End-to-end check:** the local `gemma4` model resolved the example fixture in 15 steps (131 s). A rerun took 0 API calls because every answer came from the cache.

## Open questions for the Day 2 meeting

- How does NeMo Gym's `livecodebench` verifier accept an agent's solution, or do we use the fallback evaluator?
- The exact LiveCodeBench date window, which depends on the final model choice and the models' cutoff dates.
- Which public repositories to take bug-fix commits from for the fixtures (small, permissive licence, good tests).
- The final package name (`harness_lab` is a placeholder).

## Update (2026-12-17): what changed after the experiments

- **The cache was not shared.** Each of us ran on our own laptop with our own `cache/`, so there is no
  single archive to share. `make reproduce` never needed it (it reads only `results/`), and every model
  response is also stored in the trajectories. Re-running the agents calls the API again, and the
  results differ somewhat because the API is not deterministic even at temperature 0.
- **NeMo Gym was not used.** LiveCodeBench runs through our own adapter and grader
  (`src/harness_lab/tasks/livecodebench.py`, `lcb_grader.py`), the fallback named above.
- **The ablations ran on Lightning, not Ultra.** Ultra solved 91% on the baseline, too close to the
  ceiling for harness changes to show an effect.
