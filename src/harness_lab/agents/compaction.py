"""Ablation D: context management. Full history (baseline) vs. a compacted view of it.

The agent keeps its FULL history in self.messages: trajectories, loop detection and the failure
taxonomy all read it. Only the list sent to the model is compacted. Once that list grows past
`trigger_chars`, everything except the system message, the task and the last `keep_last` messages
is compacted with one of two strategies:

  summarize  one extra model call turns the older messages (plus any earlier summary) into a
             progress summary, which replaces them. Costs tokens; may lose details.
  mask       older command outputs are replaced by a one-line placeholder; the agent's own
             commands and reasoning stay. No model call (the "observation masking" baseline).

Summary calls are model calls (counted in tokens and model_calls) but not agent steps: the step
limit still bounds actions, so compaction neither steals steps nor gets free ones.

query() is DefaultAgent.query from mini-swe-agent 2.4.6, with `self.messages` replaced by
`self._view()` in the model call.
"""

from __future__ import annotations

import time
from typing import Literal

import harness_lab  # noqa: F401
from minisweagent.agents.default import AgentConfig, DefaultAgent
from minisweagent.exceptions import LimitsExceeded, TimeExceeded

DEFAULT_SUMMARY_TEMPLATE = """\
Summarize your work on this task so far, so that you can continue from the summary alone.
Include: which files and functions you inspected and what you learned about the bug; every edit
you made (file and what changed); commands or tests you ran and their key results; what you were
about to do next. Be specific (paths, names, line numbers, error messages). Do NOT include a bash
code block."""


class CompactionAgentConfig(AgentConfig):
    compaction_strategy: Literal["summarize", "mask"] = "summarize"
    trigger_chars: int = 24_000      # compact once the model's view exceeds this (~6k tokens)
    keep_last: int = 6               # most recent messages always kept verbatim (3 steps)
    summary_template: str = DEFAULT_SUMMARY_TEMPLATE
    summary_prefix: str = "Earlier steps were removed to save space. Your summary of them:\n\n"
    masked_template: str = "[output of this earlier command removed to save space: {chars} characters]"


def _chars(messages: list[dict]) -> int:
    return sum(len(str(m.get("content") or "")) for m in messages)


class CompactionAgent(DefaultAgent):
    def __init__(self, model, env, **kwargs):
        super().__init__(model, env, config_class=CompactionAgentConfig, **kwargs)
        self._cut = 2                    # messages[2:_cut] are covered by the summary / masked
        self._summary: str | None = None
        self.compactions: list[dict] = []

    # --- the view sent to the model ------------------------------------------------------
    def _view(self) -> list[dict]:
        head, tail = self.messages[:2], self.messages[self._cut:]
        if self.config.compaction_strategy == "mask":
            return head + [self._masked(m) for m in self.messages[2:self._cut]] + tail
        if self._summary is None:
            return head + tail
        summary = self.model.format_message(role="user", content=self.config.summary_prefix + self._summary)
        return head + [summary] + tail

    def _masked(self, m: dict) -> dict:
        if m.get("role") != "user":
            return m  # keep the agent's own reasoning and commands
        return {**m, "content": self.config.masked_template.format(chars=len(str(m.get("content") or "")))}

    def _next_cut(self) -> int | None:
        """New boundary: keep at least keep_last messages, and start the kept part on an assistant
        message so the view still alternates user/assistant."""
        cut = len(self.messages) - self.config.keep_last
        while cut > self._cut and self.messages[cut].get("role") != "assistant":
            cut -= 1
        return cut if cut > self._cut else None

    def _maybe_compact(self) -> None:
        if _chars(self._view()) <= self.config.trigger_chars:
            return
        cut = self._next_cut()
        if cut is None:
            return
        before = _chars(self._view())
        if self.config.compaction_strategy == "summarize":
            self._summarize(self.messages[self._cut:cut])
        self._cut = cut
        self.compactions.append({
            "at_step": self.n_calls, "strategy": self.config.compaction_strategy,
            "cut": cut, "chars_before": before, "chars_after": _chars(self._view()),
        })

    def _summarize(self, older: list[dict]) -> None:
        # What the summarizer sees: the current view up to the cut (earlier summary included).
        head = self.messages[:2]
        prev = [] if self._summary is None else [
            self.model.format_message(role="user", content=self.config.summary_prefix + self._summary)]
        ask = self.model.format_message(role="user", content=self._render_template(self.config.summary_template))
        self._summary = self.model.complete_text(head + prev + older + [ask]).strip()

    # --- DefaultAgent.query (2.4.6), with the compacted view --------------------------------
    def query(self) -> dict:
        if 0 < self.config.step_limit <= self.n_calls or 0 < self.config.cost_limit <= self.cost:
            raise LimitsExceeded({"role": "exit", "content": "LimitsExceeded",
                                  "extra": {"exit_status": "LimitsExceeded", "submission": ""}})
        if 0 < self.config.wall_time_limit_seconds <= int(time.time() - self._start_time):
            raise TimeExceeded({"role": "exit", "content": "TimeExceeded",
                                "extra": {"exit_status": "TimeExceeded", "submission": ""}})
        self._maybe_compact()
        self.n_calls += 1
        message = self.model.query(self._view())
        self.cost += message.get("extra", {}).get("cost", 0.0)
        self.add_messages(message)
        return message

    def serialize(self, *extra_dicts) -> dict:
        return super().serialize({"info": {"compaction": {
            "events": self.compactions, "final_summary": self._summary,
        }}}, *extra_dicts)
