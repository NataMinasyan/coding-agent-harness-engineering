"""harness_lab: experiments on how the harness around a coding agent changes its results.

Importing this package configures mini-swe-agent BEFORE it is imported anywhere:
- its global config folder is redirected into the repo (.mswea/), so nobody's personal
  ~/Library/Application Support/mini-swe-agent/.env (keys, model defaults) leaks into a run;
- its startup banner is silenced;
- cost tracking errors are ignored (free models have no price in litellm's registry).
"""

import os
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]

os.environ["MSWEA_GLOBAL_CONFIG_DIR"] = str(REPO_ROOT / ".mswea")
os.environ["MSWEA_SILENT_STARTUP"] = "1"
os.environ["MSWEA_COST_TRACKING"] = "ignore_errors"

__all__ = ["REPO_ROOT"]
