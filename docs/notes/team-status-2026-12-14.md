# Status, 2026-12-14: where we are before the presentation

The presentation is on 2026-12-16.

## What we did

- Built the harness on top of mini-swe-agent: a disk cache for every model call, an isolated
  workspace per task, an automatic failure taxonomy, and `make reproduce`.
- Task sets: 20 hand-made fixtures plus 60 date-windowed LiveCodeBench problems, so 80 tasks.
- Ran 16 configurations on the frozen code (`exp-v1`):
  - baselines on both models (Ultra and Lightning);
  - 6 harness changes on Lightning: `budget-15`, `budget-60`, `planning`, `tools`,
    `compact-summary`, `compact-mask`.
- Added an analysis that compares each change against the baseline on the same tasks (paired,
  with 95% bootstrap CIs) and separates API failures from agent failures.

## What we found

1. **No harness change has a statistically clear effect.** Every 95% CI includes 0. `planning`
   (+4 pp) and `budget-60` (+4.5 pp) lean positive; `tools` leans negative (−6 pp: 8 tasks lost,
   4 won, with more format errors and loops).
2. **Compaction almost never triggered:** at most 2 of 80 tasks, because the 24,000-character
   threshold is too high for these short tasks. So `compact-summary` and `compact-mask` are
   effectively reruns of the baseline.
3. **That gives us the noise level.** The baseline and its effective reruns differ by up to
   9 points. The free API isn't deterministic even at temperature 0: only 20–35% of first
   answers matched between runs. With 1 run per configuration, differences under about 9 points
   are indistinguishable from chance.
4. **About half of all failures are the API or the time limit, not the agent:** 43 of the 87
   failed attempts across all 16 runs: 28 rate-limit errors and API timeouts, plus 15 time-limit
   stops. (Corrected on 2026-12-15; this first said 18 and 13.) On hard LiveCodeBench problems, the
   reasoning model thinks for 20,000–50,000 tokens, a single call takes more than 5 minutes,
   and the call times out.
5. **The cache distorted two configurations.** `compact-mask` and `budget-60` reused about 50%
   of their answers from the cache, because their prompts were identical to `compact-summary`
   and `budget-15` for the first steps. Cached answers take no time, so those configurations
   hit the time limit less often.
6. **Ultra is at the ceiling** (91% overall, about 95% without API failures). We were right to
   run the ablations on Lightning.

The story for the presentation: **on these tasks, harness effects are smaller than run-to-run
noise plus free-API failures, and we measured both.** This is an honest and defensible result.

## What's left

| Task | Who | When |
|---|---|---|
| Push the analysis and charts to main | Natalie | Today |
| Error analysis: read the `tools` losses, 2–3 format errors and 1 time-limit trajectory; pick 1–2 examples for the slides | Meline and Sona | Today |
| Slides, about 10: problem, setup, harness changes, results chart, failure chart, noise and API finding, cost, limitations, future work, one trajectory example | Split by section | Tomorrow |
| Repo cleanup: README status and the reproduce command; runbook updated to say the ablations ran on Lightning | Anyone, 30 min | Tomorrow |
| One timed rehearsal | All | Tomorrow evening |
| Find out when the written report is due | Anyone | Today |

## Future work (for the last slide)

- 3 or more runs per configuration, to get below the noise.
- A lower compaction threshold, so compaction actually triggers.
- A cache that isn't shared between harnesses.
- A token or time limit for reasoning models.

## Reproducing the numbers

`git pull && make reproduce` rebuilds all the tables and charts in `analysis/out/` with no API
calls. The charts for the slides are `fig_paired_diff.png`, `fig_failures.png` and
`fig_resolve_rates.png`; all the tables are in `analysis/out/analysis.md`.
