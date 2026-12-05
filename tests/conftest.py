from pathlib import Path

import pytest
import yaml

from harness_lab.tasks.fixtures import FIXTURES_DIR, load_fixture

EXAMPLE = FIXTURES_DIR / "fx000-example-word-count"
SUBMIT = "```mswea_bash_command\necho COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT\n```"


@pytest.fixture
def example_task():
    return load_fixture(EXAMPLE)


@pytest.fixture
def mock_model_config(tmp_path: Path):
    """A model config whose 'model' always answers with the submit command (no network)."""
    def make(reply: str = SUBMIT) -> Path:
        path = tmp_path / "mock-model.yaml"
        path.write_text(yaml.safe_dump({
            "name": "mock",
            "model_name": "openai/mock-model",
            "api_base_env": None,
            "api_key_env": None,
            "requests_per_minute": 0,
            "model_kwargs": {"mock_response": reply},
        }))
        return path
    return make
