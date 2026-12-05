"""Structured tools for ablation C, as small CLI scripts the agent calls from bash.

For a tool named NAME, add two files to this folder:
  NAME           an executable script (any language; Python via `#!/usr/bin/env python`)
  NAME.help.md   a few lines describing usage; added to the task prompt as {{tools_help}}

The runner copies the scripts into the workspace's bin/ (on PATH, outside the repo, so they
never show up in the agent's patch).
"""

from __future__ import annotations

import shutil
from pathlib import Path

TOOLS_DIR = Path(__file__).parent


def install_tools(names: list[str], bin_dir: Path) -> str:
    """Copy the named tools into bin_dir; return the help text for the prompt ('' if none)."""
    helps = []
    for name in names:
        script, help_file = TOOLS_DIR / name, TOOLS_DIR / f"{name}.help.md"
        if not script.exists() or not help_file.exists():
            raise FileNotFoundError(
                f"tool {name!r} needs {script} and {help_file}; see src/harness_lab/tools/__init__.py"
            )
        dest = bin_dir / name
        shutil.copy2(script, dest)
        dest.chmod(0o755)
        helps.append(help_file.read_text().strip())
    if not helps:
        return ""
    return "## Extra tools\n\nThese commands are available in your shell:\n\n" + "\n\n".join(helps)
