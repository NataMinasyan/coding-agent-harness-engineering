import pytest

from harness_lab.workspace import Workspace, WorkspaceEnvironment


@pytest.fixture
def ws(example_task):
    w = Workspace.create(example_task)
    yield w
    w.cleanup()


def env_for(ws):
    return WorkspaceEnvironment(cwd=str(ws.repo), env=ws.env(), timeout=10)


def test_commands_run_in_the_repo_copy(ws):
    out = env_for(ws).execute({"command": "pwd && ls"})
    assert out["output"].splitlines()[0].endswith("/repo")
    assert "textstats" in out["output"]


def test_api_keys_do_not_reach_the_agent(ws, monkeypatch):
    monkeypatch.setenv("NVIDIA_API_KEY", "nv-SECRET")
    out = env_for(ws).execute({"command": "env"})
    assert "nv-SECRET" not in out["output"]
    assert "HOME=" + str(ws.root / "home") in out["output"]


def test_task_python_has_pytest(ws):
    out = env_for(ws).execute({"command": "python -m pytest --version"})
    assert out["returncode"] == 0, out["output"]


@pytest.mark.parametrize("cmd", ["sudo ls", "rm -rf /", "rm -rf ~", "git push origin main"])
def test_dangerous_commands_are_blocked(ws, cmd):
    out = env_for(ws).execute({"command": cmd})
    assert out["returncode"] == 1 and out["extra"]["blocked"]


def test_timeout_is_enforced(ws):
    out = WorkspaceEnvironment(cwd=str(ws.repo), env=ws.env(), timeout=1).execute({"command": "sleep 5"})
    assert out["returncode"] == -1


def test_diff_shows_only_the_agents_changes(ws):
    env_for(ws).execute({"command": "echo '# note' >> textstats/stats.py && python -c 'import textstats'"})
    patch, files = ws.diff()
    assert files == ["textstats/stats.py"]
    assert "+# note" in patch
