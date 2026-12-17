# Experiments runbook

> **What actually happened (2026-12-17):** this runbook was written before the runs. Ultra solved 91%
> on the baseline (step 6's ceiling check), so the team ran all ablations on **Lightning** instead of
> Ultra. Wherever the commands below say `nemotron-ultra` for an ablation, the committed results use
> `nemotron-lightning`. Results and findings: see the README.

How to go from an empty `.env` to committed results. Follow the steps in order.
Steps 1–3: everyone. Step 4: one person. Step 6: everyone at the same time, each on their own key.

## 1. Get an NVIDIA API key (everyone, about 10 minutes)

Each person needs their **own** NVIDIA account: free limits are per account, so a shared key means a shared quota.

1. Go to **https://build.nvidia.com** and click **Login**. There is no separate sign-up button: enter your email, and if it has no NVIDIA account yet, the next screen creates one (name, password, confirmation email). Google or GitHub sign-in also creates an account on first use. You'll be asked to verify a phone number by SMS.
2. Open any model page and click **Get API Key** (the button name may differ slightly). Generate the key and copy it; it starts with `nvapi-`. One key works for every model in the catalog: the model is chosen by our config files, not by the key.
3. In the repo folder, open `.env` and paste the key after `NVIDIA_API_KEY=`, with no spaces or quotes. `.env` is gitignored, so the key is never committed. Never paste it anywhere else.
4. Check your account page for a credit or request cap and tell the team what it says.

### Which models

Already chosen and pinned (live catalog, 2026-12-09). Don't use any other Nemotron model.

| Config file | Exact model ID | Role |
|---|---|---|
| `configs/models/nemotron-ultra.yaml` | `nvidia/nemotron-3-ultra-550b-a55b` | strong model |
| `configs/models/nemotron-lightning.yaml` | `nvidia/nemotron-3.5-lightning-30b-a3b` | small, fast model |

Nano and Super are other sizes we don't need. Models named VL, Vision, Embed, Reward, Safety or Guard are for images, embeddings or scoring, not for writing code. If either of our IDs is missing from the catalog, tell the team **before** step 5: the config would have to change first.

## 2. Set up your machine (everyone)

```bash
cd coding-agent-harness-engineering
git checkout main && git pull
make setup                                   # skip if done before; never overwrites .env
uv run python scripts/livecodebench.py fetch # LiveCodeBench data, ~134 MB, once per machine
make test                                    # must show 0 skipped (the 2 LCB tests now run)
```

## 3. Check your key works (everyone, about 2 minutes)

```bash
uv run hl-run --model configs/models/nemotron-lightning.yaml --harness configs/harness/baseline.yaml --tasks fixtures --limit 1 --smoke
uv run hl-run --model configs/models/nemotron-ultra.yaml     --harness configs/harness/baseline.yaml --tasks fixtures --limit 1 --smoke
```

Each should print a `[PASS]` or `[fail]` line. A `fail` is fine (the model just didn't solve it); an **error** is not. Post errors in the team chat.

## 4. Pilot (one person, about 30–60 minutes)

```bash
for m in nemotron-ultra nemotron-lightning; do
  for t in fixtures livecodebench; do
    uv run hl-run --model configs/models/$m.yaml --harness configs/harness/baseline.yaml --tasks $t --limit 5 --smoke --workers 3
  done
done
```

Write down, per model: tasks resolved, API calls per task, seconds per task.

**Done (2026-12-13, PR #3):**

| Model | Fixtures | LiveCodeBench | Calls per task | Time per task |
|---|---|---|---|---|
| Ultra | 5/5 | 5/5 | 17 / 12 | about 1.5–2.5 min |
| Lightning | 4/5 | 4/5 | 15 / 6 | about 2 min on LCB (fixture times inflated by API stalls, now fixed) |

**Decisions:**

- **Main model for the ablations: `nemotron-ultra`** (team decision). Watch for a ceiling effect, see step 6.
- **Number of runs:** 1 run per configuration. The temperature is 0, so repeat runs are nearly identical, and 80 tasks give meaningful bootstrap confidence intervals. If time is left at the end, add baseline runs 2 and 3 (`RUN=2`, `RUN=3`) to measure run-to-run noise.

## 5. Freeze the code (one person, once)

Everyone must run the same code, or the results can't be compared.

```bash
git tag exp-v1 && git push origin exp-v1
```

Everyone then runs, before step 6:

```bash
git fetch --tags && git checkout exp-v1
make test          # 60 passed, 0 skipped
```

`git checkout exp-v1` leaves you on the tag, not on a branch. That's fine for running; step 7 switches back to `main` before committing. **No changes to code or configs until all runs are done.** Each run's `meta.json` records the commit and whether there were uncommitted changes.

## 6. Run (everyone at the same time, each on their own key)

Split by configuration, not by task. Each person runs their list one configuration at a time, so only one run uses a key at any moment (the rate limiter works per process).

| Who | Configurations |
|---|---|
| Natalie | `baseline` × both models |
| Meline | `tools`, `compact-summary`, `compact-mask` |
| Sona | `planning`, `budget-15`, `budget-60` |

**Natalie**
```bash
caffeinate -i bash -c 'for m in nemotron-ultra nemotron-lightning; do for t in fixtures livecodebench; do
  make run MODEL=$m HARNESS=baseline TASKS=$t RUN=1 WORKERS=3 || exit 1; done; done'
```

**Meline**
```bash
caffeinate -i bash -c 'for h in tools compact-summary compact-mask; do for t in fixtures livecodebench; do
  make run MODEL=nemotron-ultra HARNESS=$h TASKS=$t RUN=1 WORKERS=3 || exit 1; done; done'
```

**Sona**
```bash
caffeinate -i bash -c 'for h in planning budget-15 budget-60; do for t in fixtures livecodebench; do
  make run MODEL=nemotron-ultra HARNESS=$h TASKS=$t RUN=1 WORKERS=3 || exit 1; done; done'
```

- `caffeinate -i` keeps the Mac awake. Keep it plugged in and the terminal open.
- From the pilot: one configuration over all 80 tasks is about 1,100 API calls and roughly an hour, so 2–3 hours per person.

### Check after your first configuration

- **Ceiling (Natalie, after the Ultra baseline):** run `make reproduce`. If Ultra resolves around 95% or more, the harness changes have almost no room to show an effect. Tell the team at once: the ablations can still be rerun on Lightning.
- **Step budget 60 (Sona):** the baseline also has a 20-minute time limit per task. If many `budget-60` tasks end with `TimeExceeded` instead of `LimitsExceeded`, the clock cut them off, not the step count. Note it for the report.

### If a run stops

Crash, closed laptop or network loss: continue it; finished tasks and cached answers are reused.

```bash
uv run hl-run --model configs/models/MODEL.yaml --harness configs/harness/HARNESS.yaml --tasks TASKS --run 1 --workers 3 --resume
```

Then restart your loop **without** the configurations already finished: `make run` refuses a finished one ("exists") and stops the loop.

## 7. Hand in results (everyone, when finished)

```bash
git checkout main && git pull       # results/ folders stay in place when you switch
git add results/
git commit -m "Results: <your configs>"
git push
```

Every run writes its own folder, so there are no merge conflicts. Also zip your cache (`zip -r cache-<name>.zip cache/`) and put it in the team drive: it isn't in git, but it lets anyone repeat the runs without API calls.

## 8. Check the combined results (anyone)

```bash
git pull && make reproduce
```

Prints every configuration with resolve rate, 95% confidence interval, steps, tokens and time, and writes `analysis/out/summary.csv`.

## Rules

- Never commit `.env` or put a key anywhere else.
- Never edit or delete a folder in `results/`. A repeat is a new `RUN=` number.
- Only one running process per key.
- Debug with `make smoke` (local model), not the free API.
