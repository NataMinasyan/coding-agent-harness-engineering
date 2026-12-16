"""Stretch goal: persistent scratchpad memory.

The agent gets a notes file outside the repo (`~/NOTES.md`; HOME is the task's private home
folder, so the notes never show up in the patch or the evaluation). The task prompt tells it to
keep its plan, findings and progress there. After every command, the harness appends the current
notes to the command's output, so the latest notes are always at the end of what the model reads,
however long the conversation gets.

Using the notes is mandatory, not just offered: in a pilot where they were only offered, Lightning
never wrote to them. So the prompt says the first command must write a plan, and the harness adds
a reminder below the notes while they are empty or haven't changed for `scratchpad_stale_after`
steps.

Only change vs. baseline: the agent class. Writing the notes is an ordinary bash command, so it
costs a step like any other; reading them costs nothing.

The notes persist within one task. Memory across tasks is left as future work (it would make
results depend on the order tasks run in, and runs use several workers in parallel).
"""

from __future__ import annotations

from pathlib import Path

import harness_lab  # noqa: F401
from minisweagent.agents.default import AgentConfig, DefaultAgent

DEFAULT_INSTRUCTIONS = """\
## Scratchpad

You have a persistent notes file at `~/NOTES.md` (outside the repository; it is not part of your
changes). Use it as your working memory: your plan, what you have found (files, functions, causes),
what you changed, and what is left to do.

Your FIRST command must write your plan to `~/NOTES.md`. After that, update the notes whenever you
learn something important or finish a step of the plan. Update them with ordinary commands, e.g.

```mswea_bash_command
cat <<'EOF' > ~/NOTES.md
Plan: ...
Found: ...
Next: ...
EOF
```

After every command, the current contents of `~/NOTES.md` are shown to you below the output."""


class ScratchpadAgentConfig(AgentConfig):
    scratchpad_file: str = "NOTES.md"        # relative to the task's HOME folder
    scratchpad_instructions: str = DEFAULT_INSTRUCTIONS
    scratchpad_max_chars: int = 4000         # longer notes are cut, to bound the prompt
    scratchpad_template: str = "<scratchpad file=\"~/{file}\">\n{notes}\n</scratchpad>"
    scratchpad_empty: str = "(empty)"
    scratchpad_stale_after: int = 5          # remind after this many steps without a change (0 = never)
    scratchpad_empty_reminder: str = (
        "Your notes are empty. Your next command must write your plan to ~/NOTES.md.")
    scratchpad_stale_reminder: str = (
        "Your notes haven't changed in {steps} steps. Update ~/NOTES.md with what you have learned "
        "and what is left to do.")


class ScratchpadAgent(DefaultAgent):
    def __init__(self, model, env, **kwargs):
        super().__init__(model, env, config_class=ScratchpadAgentConfig, **kwargs)
        home = (getattr(env.config, "env", None) or {}).get("HOME")
        if not home:
            raise ValueError("ScratchpadAgent needs an environment with HOME set (the task's home folder)")
        self.notes_path = Path(home) / self.config.scratchpad_file
        self.updates: list[int] = []     # steps after which the notes had changed
        self._last_notes = ""
        self._last_change = 0            # step at which the notes last changed
        self.reminders = 0

    def run(self, task: str = "", **kwargs) -> dict:
        # The instructions go where the task prompt puts tool help ({{tools_help}} in baseline.yaml).
        extra = kwargs.get("tools_help") or ""
        kwargs["tools_help"] = "\n\n".join(p for p in (extra, self.config.scratchpad_instructions) if p)
        return super().run(task, **kwargs)

    def read_notes(self) -> str:
        try:
            return self.notes_path.read_text(errors="replace").strip()
        except (FileNotFoundError, IsADirectoryError):
            return ""

    def execute_actions(self, message: dict) -> list[dict]:
        observations = super().execute_actions(message)
        notes = self.read_notes()
        if notes != self._last_notes:
            self.updates.append(self.n_calls)
            self._last_notes = notes
            self._last_change = self.n_calls
        if observations:
            shown = notes or self.config.scratchpad_empty
            if len(shown) > self.config.scratchpad_max_chars:
                shown = shown[: self.config.scratchpad_max_chars] + "\n[... notes cut: too long ...]"
            block = self.config.scratchpad_template.format(file=self.config.scratchpad_file, notes=shown)
            reminder = self._reminder(notes)
            if reminder:
                self.reminders += 1
                block += "\n" + reminder
            last = observations[-1]
            last["content"] = f"{last.get('content') or ''}\n\n{block}"
        return observations

    def _reminder(self, notes: str) -> str:
        if not notes:
            return self.config.scratchpad_empty_reminder
        stale = self.n_calls - self._last_change
        every = self.config.scratchpad_stale_after
        if every > 0 and stale > 0 and stale % every == 0:
            return self.config.scratchpad_stale_reminder.format(steps=stale)
        return ""

    def serialize(self, *extra_dicts) -> dict:
        return super().serialize({"info": {"scratchpad": {
            "updates_at_steps": self.updates, "reminders": self.reminders,
            "final_notes": self.read_notes(),
        }}}, *extra_dicts)
