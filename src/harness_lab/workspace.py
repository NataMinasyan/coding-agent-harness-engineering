"""Throwaway per-task workspaces and the environment the agent's commands run in.

No Docker (ADR 0001): commands run on the host, so this module limits the damage:
- every task gets a fresh temp folder:  <tmp>/hl-xxxx/{repo/, bin/, home/, tmp/};
- commands start in repo/ with a SCRUBBED environment: none of our API keys or personal
  variables; HOME and TMPDIR point inside the temp folder;
- Python and pytest come from .task-env (a separate venv), so the agent can't break ours;
- a small blocklist rejects obviously dangerous commands;
- the repo is a fresh git repo, so the agent's patch is simply `git diff`.
"""

from __future__ import annotations

import platform
import re
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import harness_lab  # noqa: F401
from minisweagent.environments.local import LocalEnvironment, LocalEnvironmentConfig, _run
from minisweagent.utils.serialize import recursive_merge

from harness_lab import REPO_ROOT
from harness_lab.tasks import Task

TASK_ENV = REPO_ROOT / ".task-env"

DEFAULT_BLOCKED = [
    r"\bsudo\b",
    r"\brm\s+(-\w*\s+)*(/|~|\$HOME)(\s|$)",
    r"\bgit\s+push\b",
    r"\bcurl\b.*\|\s*(ba)?sh",
    r"\bshutdown\b|\breboot\b",
    r"\bmkfs\b|\bdd\s+if=",
]

_GIT_ENV = {
    "GIT_AUTHOR_NAME": "harness-lab",
    "GIT_AUTHOR_EMAIL": "harness-lab@localhost",
    "GIT_COMMITTER_NAME": "harness-lab",
    "GIT_COMMITTER_EMAIL": "harness-lab@localhost",
    "GIT_CONFIG_GLOBAL": "/dev/null",
    "GIT_CONFIG_NOSYSTEM": "1",
}


def task_python() -> Path:
    py = TASK_ENV / "bin" / "python"
    if not py.exists():
        raise RuntimeError(f"{py} not found. Run `make setup` first.")
    return py


@dataclass
class Workspace:
    root: Path

    @property
    def repo(self) -> Path:
        return self.root / "repo"

    @property
    def bin(self) -> Path:
        return self.root / "bin"

    @classmethod
    def create(cls, task: Task) -> "Workspace":
        root = Path(tempfile.mkdtemp(prefix="hl-"))
        ws = cls(root)
        shutil.copytree(task.repo_dir, ws.repo)
        for sub in ("bin", "home", "tmp"):
            (root / sub).mkdir()
        _git(ws.repo, "init", "-q")
        (ws.repo / ".git" / "info" / "exclude").write_text("__pycache__/\n.pytest_cache/\n*.pyc\n")
        _git(ws.repo, "add", "-A")
        _git(ws.repo, "commit", "-q", "-m", "task start")
        return ws

    def env(self) -> dict[str, str]:
        task_python()  # fail early with a clear message
        return {
            "PATH": f"{self.bin}:{TASK_ENV / 'bin'}:/usr/bin:/bin:/usr/sbin:/sbin",
            "HOME": str(self.root / "home"),
            "TMPDIR": str(self.root / "tmp"),
            "LANG": "en_US.UTF-8",
            "PAGER": "cat",
            "MANPAGER": "cat",
            "GIT_PAGER": "cat",
            "PIP_PROGRESS_BAR": "off",
            "TQDM_DISABLE": "1",
            "PYTHONDONTWRITEBYTECODE": "1",
            **_GIT_ENV,
        }

    def diff(self) -> tuple[str, list[str]]:
        """The agent's patch against the task start, and the files it touches."""
        _git(self.repo, "add", "-A")
        patch = _git(self.repo, "diff", "--cached", "HEAD")
        files = [f for f in _git(self.repo, "diff", "--cached", "--name-only", "HEAD").splitlines() if f]
        return patch, files

    def cleanup(self) -> None:
        shutil.rmtree(self.root, ignore_errors=True)


def _git(cwd: Path, *args: str) -> str:
    out = subprocess.run(
        ["git", *args], cwd=cwd, env={"PATH": "/usr/bin:/bin", **_GIT_ENV},
        capture_output=True, text=True, check=True,
    )
    return out.stdout


class WorkspaceEnvironmentConfig(LocalEnvironmentConfig):
    blocked_patterns: list[str] = DEFAULT_BLOCKED


class WorkspaceEnvironment(LocalEnvironment):
    """mini-swe-agent's LocalEnvironment, minus os.environ, plus a command blocklist."""

    def __init__(self, **kwargs):
        super().__init__(config_class=WorkspaceEnvironmentConfig, **kwargs)
        if not self.config.cwd:
            raise ValueError("WorkspaceEnvironment needs an explicit cwd (the task's repo folder)")

    def execute(self, action: dict, cwd: str = "", *, timeout: int | None = None) -> dict[str, Any]:
        command = action.get("command", "")
        for pattern in self.config.blocked_patterns:
            if re.search(pattern, command):
                return {
                    "output": f"Command blocked by the harness safety rules (pattern: {pattern}).",
                    "returncode": 1,
                    "exception_info": "",
                    "extra": {"blocked": True},
                }
        try:
            # self.config.env only: unlike LocalEnvironment, do NOT merge os.environ (API keys!)
            result = _run(command, cwd or self.config.cwd, self.config.env, timeout or self.config.timeout)
            output = {"output": result.stdout, "returncode": result.returncode, "exception_info": ""}
        except Exception as e:
            raw = getattr(e, "output", None)
            raw = raw.decode("utf-8", errors="replace") if isinstance(raw, bytes) else (raw or "")
            output = {
                "output": raw,
                "returncode": -1,
                "exception_info": f"An error occurred while executing the command: {e}",
                "extra": {"exception_type": type(e).__name__, "exception": str(e)},
            }
        self._check_finished(output)
        return output

    def get_template_vars(self, **kwargs) -> dict[str, Any]:
        # LocalEnvironment also merges os.environ here; we don't.
        return recursive_merge(self.config.model_dump(), platform.uname()._asdict(), kwargs)

    def serialize(self) -> dict:
        data = super().serialize()
        data["info"]["config"]["environment"].pop("env", None)  # paths only, but keep trajectories small
        return data

