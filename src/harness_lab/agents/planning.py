"""Ablation A: a planning step before the first command.

Before the first normal step, the agent makes one extra model call asking for a plan with no
command, and the plan stays in the conversation. The call counts toward step_limit, so planning
isn't given free extra steps.
"""

from __future__ import annotations

import harness_lab  # noqa: F401
from minisweagent.agents.default import AgentConfig, DefaultAgent


class PlanningAgentConfig(AgentConfig):
    planning_template: str
    after_plan_message: str = "Good. Now carry out your plan, one command per response."


class PlanningAgent(DefaultAgent):
    def __init__(self, model, env, **kwargs):
        super().__init__(model, env, config_class=PlanningAgentConfig, **kwargs)
        self._planned = False

    def step(self) -> list[dict]:
        if not self._planned:
            self._planned = True
            self._plan()
        return super().step()

    def _plan(self) -> None:
        ask = self.model.format_message(role="user", content=self._render_template(self.config.planning_template))
        self.add_messages(ask)
        self.n_calls += 1
        plan = self.model.complete_text(self.messages)
        self.add_messages(
            self.model.format_message(role="assistant", content=plan, extra={"planning": True}),
            self.model.format_message(role="user", content=self.config.after_plan_message),
        )
