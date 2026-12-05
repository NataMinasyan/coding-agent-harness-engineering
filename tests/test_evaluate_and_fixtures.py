import sys

from harness_lab import REPO_ROOT
from harness_lab.evaluate import evaluate_fixture

sys.path.insert(0, str(REPO_ROOT / "scripts"))
from validate_fixtures import check  # noqa: E402


def test_original_repo_is_not_resolved(example_task):
    r = evaluate_fixture(example_task, example_task.repo_dir)
    assert not r.resolved
    assert not any(r.fail_to_pass.values())
    assert all(r.pass_to_pass.values())


def test_example_fixture_validates(example_task):
    assert check(REPO_ROOT / "tasks" / "fixtures" / "fx000-example-word-count") == []
