"""Agent classes selected by `agent_class:` in a harness config.

Use mini-swe-agent's DefaultAgent unchanged where possible. Add a subclass here only for a
variant that config alone can't express, and keep each subclass's change to ONE thing.
"""

from __future__ import annotations

import harness_lab  # noqa: F401
from minisweagent.agents.default import DefaultAgent

from harness_lab.agents.compaction import CompactionAgent
from harness_lab.agents.planning import PlanningAgent
from harness_lab.agents.scratchpad import ScratchpadAgent

AGENT_CLASSES = {
    "default": DefaultAgent,
    "planning": PlanningAgent,
    "compaction": CompactionAgent,
    "scratchpad": ScratchpadAgent,
}


def get_agent_class(name: str):
    try:
        return AGENT_CLASSES[name]
    except KeyError:
        raise ValueError(f"unknown agent_class {name!r}; choose from {sorted(AGENT_CLASSES)}") from None
