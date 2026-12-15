# Error analysis: why `tools` lost, format errors, time-limit stops

Meline, 2026-12-15. Source: the `exp-v1` run-1 trajectories in `results/` (all configurations) and,
for the `tools`, `compact-summary` and `compact-mask` runs, the raw model answers in the local
`cache/` (trajectories do not keep a rejected answer; see finding 2). All on Lightning unless
stated otherwise.

## Summary

1. **The `tools` losses are mostly format failures, not reasoning failures.** Of the 9 tasks the
   baseline solved and `tools` did not: 4 ended in `RepeatedFormatError`, 3 were labelled `loop`
   and 2 were wrong solutions. In 5 of the 9 the model ran a placeholder (`your_command_here` or
   `<action>`) as if it were a command.
2. **Format errors are Lightning's main weakness in every configuration.** At least one format
   error happened in 55 of 80 baseline tasks; the agent usually recovers. Ultra had them in 3 of 80.
   `tools` makes them worse (76 of 80 tasks, 141 error messages); `planning` makes them rarer
   (34 of 80, 47 messages).
3. **Adding tools makes Lightning invent a tool-call syntax.** With `search`, `view` and `edit`
   described in the prompt, the model often wrote XML-like tags (`<search --files paginate>`,
   `<view_path>solution.py</view_path>`) instead of a bash block, the format it was likely trained
   on for native tool calling.
4. **Time-limit stops are long reasoning, not slow agents.** In the `tools` and baseline stops,
   single calls took 3 to 5 minutes and produced 16,000 to 23,000 tokens of hidden reasoning.

## 1. The 9 `tools` losses

| Task | Label | What happened |
|---|---|---|
| fx108-pagination-last-page | format_errors | Copied the format example (ran `<action>`), then wrote `<search --files paginate>` tags and invented the tool's output. Gave up after 5 calls, 16 s. |
| lcb-3768 | format_errors | Wrote 4 to 8 bash blocks per answer, planning the whole task at once. |
| lcb-3771 | format_errors | Wrote `<view_path>solution.py</view_path>` four times in a row. |
| lcb-3811 | format_errors | Several blocks per answer, then `<mswea_bash_command>` as an XML tag. |
| lcb-abc400_a | loop | Ran `your_command_here` **30 times in a row** until the step limit (example A). |
| lcb-3720 | loop → time limit | Ran `view run_examples.py 152` 4 times, then 3 calls of 3 to 5 min each; never wrote a solution. |
| lcb-3791 | loop (really a wrong solution) | Fought the `edit` tool's SEARCH/REPLACE format (example B), fell back to `cat > solution.py`. Passed 38 of 42 hidden tests. |
| lcb-3714 | wrong_edit | Passed the examples and 41 of 43 hidden tests. |
| lcb-3751 | wrong_edit | Passed 29 of 42 hidden tests. |

`tools` also **won** 8 tasks that the baseline lost, but 4 of those were baseline format errors and
3 were baseline time limits. Most of the difference between the two runs is format and API noise
in both directions, which is consistent with the CI including 0.

The taxonomy labelled lcb-3791 `loop` because `view solution.py` appears 3 times in a row, but the
agent submitted a mostly correct solution. The loop rule over-counts when an agent re-reads a file.

## 2. Format errors across all configurations

Counted from every trajectory: tasks with at least one `Format error` message, and how many of
those still ended resolved.

| Configuration | Tasks with a format error | Format error messages | Still resolved | Ran a placeholder command |
|---|---|---|---|---|
| Lightning baseline | 55 / 80 | 91 | 43 | 1 task |
| Lightning budget-15 | 60 / 80 | 97 | 48 | 2 tasks |
| Lightning budget-60 | 59 / 80 | 96 | 51 | 2 tasks |
| Lightning planning | **34 / 80** | **47** | 32 | 0 |
| Lightning tools | **76 / 80** | **141** | 63 | **11 tasks** |
| Lightning compact-summary | 65 / 80 | 107 | 59 | 1 task |
| Lightning compact-mask | 62 / 80 | 116 | 56 | 1 task |
| Ultra baseline | 3 / 80 | 5 | 2 | 0 |

Three patterns produce almost all of them:

- **Copying the format example.** The system prompt shows
  ```` ```mswea_bash_command\nyour_command_here\n``` ```` and the format-error message shows
  `<action>`. Lightning sometimes repeats these literally, and since they are one valid block, the
  harness runs them.
- **Several actions per answer.** The model writes the whole plan as 4 to 10 bash blocks,
  sometimes with invented outputs between them.
- **Invented tool-call tags** (only with `tools`; see finding 3 in the summary).

**A harness detail that makes recovery harder.** When an answer is rejected, mini-swe-agent adds
only the error message to the history; the rejected answer is kept in `extra.model_response`, but
the model never sees it. On its next call the model sees *"Format error: Expected exactly 1
action, found 0"* with no record of what it wrote. After 3 errors in a row
(`max_consecutive_format_errors: 3`) the task ends.

Why `planning` helps is a hypothesis, not tested: its first step asks for a plan in plain text, so
the model may get the "write the whole plan" urge out before it starts writing actions.

## 3. Time-limit stops

Example: `tools` on lcb-3720, calls 19 to 22 from the cache:

| Call | Latency | Output tokens | Hidden reasoning (chars) |
|---|---|---|---|
| 19 | 294 s | 21,823 | 73,747 |
| 20 | 195 s | 16,588 | 52,906 |
| 22 | 229 s | 23,135 | 71,848 |

Earlier calls in the same task took 1 to 2 s. The agent spent the first ~12 minutes on cheap,
repeated actions and then three long reasoning calls used up the 20-minute limit before it wrote
any code. The baseline's 6 time-limit stops look the same: 1 to 7 calls, 26,000 to 44,000 output
tokens in total.

## Examples for the slides

### Example A: 30 steps of `your_command_here` (tools, lcb-abc400_a)

The system prompt's format example:

````
```mswea_bash_command
your_command_here
```
````

The agent's every command, steps 1 to 30:

```
$ your_command_here
/bin/sh: your_command_here: command not found        (exit 127)
$ your_command_here
/bin/sh: your_command_here: command not found        (exit 127)
... 28 more times ...
exit: LimitsExceeded (30 steps)
```

The baseline solved this problem. Takeaway: a weaker model copies the prompt's example literally,
and nothing in the harness notices the same failing command repeating; a loop detector that stops
or warns after 3 identical commands would have saved 27 steps.

### Example B: the model's idea of a tool call vs. ours (tools, fx108)

What the prompt asks for:

````
```mswea_bash_command
search --files paginate
```
````

What Lightning wrote (first answer, raw from the cache):

```
<view PATH=".">
</view>
<search --files "paginate">
</search>
<search PATTERN "Paginator" --glob "*.py">
</search>
```

and on a later call it invented the tool's answer too:

```
<search --files paginate>
<returncode>0</returncode>
<output>
/Users/username/Code/paginate
</output>
```

3 rejections in a row ended the task after 16 seconds. The baseline, which has no tool
descriptions in its prompt, solved it. Takeaway: describing tools in the prompt made the model
reach for a native tool-call format the text harness does not accept; a harness with real
function calling, or one that accepts these tags, might turn `tools` from a loss into a win.

## Suggestions (future work)

- Stop or warn after 3 identical commands (live loop detection, not just a post-hoc label).
- Do not run commands that equal the prompt's placeholder text.
- Show the rejected answer back to the model in the format-error message.
- Use native function calling for `tools` instead of tools described in text.
- Fix the `loop` label so re-reading a file before a successful submit does not count.
