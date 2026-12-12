"""The ablation C tools (src/harness_lab/tools/), run the way the agent runs them: from bash in a workspace."""

import pytest

from harness_lab.tools import install_tools
from harness_lab.workspace import Workspace, WorkspaceEnvironment


class Shell:
    def __init__(self, ws, help_text):
        self.ws, self.help = ws, help_text
        self.env = WorkspaceEnvironment(cwd=str(ws.repo), env=ws.env(), timeout=20)

    def __call__(self, cmd):
        return self.env.execute({"command": cmd})

    def read(self, rel):
        return (self.ws.repo / rel).read_text()


@pytest.fixture
def sh(example_task):
    ws = Workspace.create(example_task)
    yield Shell(ws, install_tools(["search", "view", "edit"], ws.bin))
    ws.cleanup()


def edit_cmd(path, old, new):
    return f"edit {path} <<'EOF'\n<<<<<<< SEARCH\n{old}\n=======\n{new}\n>>>>>>> REPLACE\nEOF"


def test_help_mentions_every_tool(sh):
    for name in ("search", "view", "edit"):
        assert f"### {name}" in sh.help


def test_search_finds_text_and_files(sh):
    out = sh("search 'def words'")
    assert out["returncode"] == 0 and "textstats/tokenize.py:" in out["output"]
    assert "tokenize.py" in sh("search --files token")["output"]
    assert sh("search no_such_thing_anywhere")["returncode"] == 1


def test_view_numbers_lines_and_windows(sh):
    lines = sh("view textstats/tokenize.py 1 3")["output"].splitlines()
    assert lines[0].startswith("[textstats/tokenize.py: lines 1-3 of")
    assert lines[1].lstrip().startswith("1  ")


def test_edit_replaces_unique_text(sh):
    out = sh(edit_cmd("textstats/tokenize.py", 'text.split(" ")', "text.split()"))
    assert out["returncode"] == 0, out["output"]
    assert "text.split()" in sh.read("textstats/tokenize.py")


def test_edit_refuses_missing_text_and_leaves_file(sh):
    before = sh.read("textstats/tokenize.py")
    out = sh(edit_cmd("textstats/tokenize.py", "this text is not there", "x"))
    assert out["returncode"] == 1 and "not found" in out["output"]
    assert sh.read("textstats/tokenize.py") == before


def test_edit_rejects_syntax_errors(sh):
    before = sh.read("textstats/tokenize.py")
    out = sh(edit_cmd("textstats/tokenize.py", "def words(text: str) -> list[str]:", "def words(text: str) -> list[str]"))
    assert out["returncode"] == 1 and "invalid Python" in out["output"]
    assert sh.read("textstats/tokenize.py") == before


def test_edit_create_never_overwrites(sh):
    assert sh("edit new_mod.py --create <<'EOF'\nX = 1\nEOF")["returncode"] == 0
    assert sh.read("new_mod.py") == "X = 1\n"
    assert sh("edit new_mod.py --create <<'EOF'\nX = 2\nEOF")["returncode"] == 1
