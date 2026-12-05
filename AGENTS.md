# AGENTS.md: instructions for coding agents working on THIS repository

(Not the AGENTS.md ablation: that would be a file inside a task's repo.)

## Commands
- Install: `make setup`
- Test: `make test` (must pass before any commit; uses a fake model, no network)
- Fixtures: `make validate-fixtures`

## Rules
- Never put API keys, base URLs or model IDs in code. They live in `configs/models/*.yaml` and `.env`.
- Never call a real model API from tests. Use litellm's `mock_response` (see `tests/conftest.py`).
- Never modify or delete anything under `results/<run>/`: results are append-only.
- A new harness variant is a new YAML in `configs/harness/` that `extends: baseline.yaml` and changes
  one setting. Add Python (in `src/harness_lab/agents/` or `tools/`) only when config can't express it.
- All model calls go through `harness_lab.model.CachedModel`; all agent commands through
  `harness_lab.workspace.WorkspaceEnvironment`. Don't bypass either.
- mini-swe-agent is a pinned dependency. Don't copy its source into this repo; subclass it.
- Python 3.13 (>= 3.13.14), dependencies managed with uv. Pin exact versions.
