.PHONY: setup test validate-fixtures smoke run reproduce clean-smoke

# Defaults for `make run`; override on the command line: make run MODEL=nemotron-ultra HARNESS=planning RUN=2
MODEL ?= local-ollama
HARNESS ?= baseline
TASKS ?= fixtures
RUN ?= 1
WORKERS ?= 1

setup:            ## install our env (.venv) and the agent's separate env (.task-env)
	uv sync
	uv venv --allow-existing --python 3.13 .task-env
	uv pip install --python .task-env/bin/python -r tasks/task-env-requirements.txt
	@test -f .env || (cp .env.example .env && echo "Created .env from .env.example: add your keys.")

test:             ## unit + end-to-end tests with a fake model (no API calls)
	uv run pytest -q

validate-fixtures: ## every fixture: tests fail before the fix, pass with reference.patch
	uv run python scripts/validate_fixtures.py

smoke:            ## one task, local Ollama model, scratch output in results/_smoke/
	uv run hl-run --model configs/models/local-ollama.yaml --harness configs/harness/$(HARNESS).yaml \
	  --tasks $(TASKS) --limit 1 --smoke --include-examples

run:              ## a real experiment run (append-only results folder)
	uv run hl-run --model configs/models/$(MODEL).yaml --harness configs/harness/$(HARNESS).yaml \
	  --tasks $(TASKS) --run $(RUN) --workers $(WORKERS)

reproduce:        ## rebuild every table and chart from committed results, no API calls
	uv run python analysis/summarize.py
	uv run python analysis/compare.py
	uv run python analysis/plots.py

clean-smoke:
	rm -rf results/_smoke
