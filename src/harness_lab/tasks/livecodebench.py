"""LiveCodeBench problems as agent tasks (ADR 0001, "fallback": our own evaluator, no NeMo Gym).

Data: livecodebench/code_generation_lite on HuggingFace, file test6.jsonl (release_v6, contest
dates 2025-01-04 .. 2025-04-06), pinned to one dataset commit and downloaded to cache/ by
`python scripts/livecodebench.py fetch`. `... select` applies tasks/livecodebench/window.yaml and
freezes the chosen ids in tasks/livecodebench/problem_ids.txt (committed).

Each problem becomes a workspace with:
  problem.md          the statement
  solution.py         empty (stdin problems) or LeetCode's `class Solution` starter code
  public_tests.json   the public examples
  run_examples.py     our grader (tasks/lcb_grader.py), so the agent can check the examples
The private tests stay outside the workspace (cache/livecodebench/tasks/<id>/hidden_tests.json)
and are run only by the evaluator, together with the public ones, as LCB's own scoring does.
"""

from __future__ import annotations

import base64
import json
import pickle
import shutil
import urllib.request
import zlib
from pathlib import Path

import yaml

from harness_lab import REPO_ROOT
from harness_lab.tasks import Task

LCB_DIR = REPO_ROOT / "tasks" / "livecodebench"
DATA_DIR = REPO_ROOT / "cache" / "livecodebench"
DATASET_REVISION = "0fe84c3912ea0c4d4a78037083943e8f0c4dd505"  # HF commit, 2025-06-05
DATA_FILE = "test6.jsonl"
DATA_URL = f"https://huggingface.co/datasets/livecodebench/code_generation_lite/resolve/{DATASET_REVISION}/{DATA_FILE}"
GRADER = Path(__file__).with_name("lcb_grader.py")
TEST_TIMEOUT_S = 6


# --- data ----------------------------------------------------------------------------------
def fetch(force: bool = False) -> Path:
    path = DATA_DIR / DATA_FILE
    if path.exists() and not force:
        return path
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".part")
    print(f"downloading {DATA_URL} (~134 MB) ...")
    urllib.request.urlretrieve(DATA_URL, tmp)
    tmp.replace(path)
    return path


def iter_rows(path: Path | None = None):
    path = path or DATA_DIR / DATA_FILE
    if not path.exists():
        raise FileNotFoundError(f"{path} missing. Run: uv run python scripts/livecodebench.py fetch")
    with path.open(encoding="utf-8") as f:
        for line in f:
            if line.strip():
                yield json.loads(line)


class _StringsOnly(pickle.Unpickler):
    """The private tests are a pickled JSON *string*. Refuse anything that needs a class, so a
    tampered dataset file can't run code when we load it."""

    def find_class(self, module, name):
        raise pickle.UnpicklingError(f"refusing to unpickle {module}.{name}")


def decode_private(s: str) -> list[dict]:
    try:
        return json.loads(s)
    except json.JSONDecodeError:
        import io

        raw = zlib.decompress(base64.b64decode(s.encode("utf-8")))
        return json.loads(_StringsOnly(io.BytesIO(raw)).load())


def fn_name(row: dict) -> str | None:
    meta = json.loads(row.get("metadata") or "{}")
    return meta.get("func_name")


# --- selection (window.yaml -> problem_ids.txt) --------------------------------------------
def window() -> dict:
    return yaml.safe_load((LCB_DIR / "window.yaml").read_text())


def in_window(row: dict, w: dict) -> bool:
    day = row["contest_date"][:10]
    f = w.get("filters") or {}
    return (
        (not w.get("release_date_from") or day >= str(w["release_date_from"]))
        and (not w.get("release_date_to") or day <= str(w["release_date_to"]))
        and (not f.get("platforms") or row["platform"] in f["platforms"])
        and (not f.get("difficulty") or row["difficulty"] in f["difficulty"])
        and row["question_id"] not in set(w.get("exclude") or [])
    )


def select(rows=None) -> list[str]:
    """Problems in the window, spread evenly over the date-sorted list down to `sample_size`
    (deterministic, keeps the platform/difficulty/date mix)."""
    w = window()
    cands = sorted((r for r in (rows or iter_rows()) if in_window(r, w)),
                   key=lambda r: (r["contest_date"], r["question_id"]))
    n = int(w.get("sample_size") or len(cands))
    if n >= len(cands):
        return [r["question_id"] for r in cands]
    return [cands[int(i * len(cands) / n)]["question_id"] for i in range(n)]


def problem_ids() -> list[str]:
    lines = (LCB_DIR / "problem_ids.txt").read_text().splitlines()
    return [x.strip() for x in lines if x.strip() and not x.startswith("#")]


# --- tasks ---------------------------------------------------------------------------------
def problem_statement(row: dict) -> str:
    fn = fn_name(row)
    how = (f"Implement the method `{fn}` of `class Solution` in solution.py (the starter code is already there)."
           if fn else "Write a complete program in solution.py that reads the input from standard input "
                      "and prints the answer to standard output.")
    return (
        f"# {row['question_title']}\n\n{row['question_content'].strip()}\n\n---\n\n"
        f"{how} Check it against the examples with `python run_examples.py`. Hidden tests with more "
        f"cases decide whether the solution is accepted; each test must finish within {TEST_TIMEOUT_S} seconds. "
        "Only solution.py is graded."
    )


def materialize(row: dict, root: Path = DATA_DIR / "tasks") -> Path:
    """Write the workspace template and hidden tests for one problem; return its folder."""
    tdir = root / row["question_id"]
    repo = tdir / "repo"
    if repo.exists():
        shutil.rmtree(repo)
    repo.mkdir(parents=True)
    fn = fn_name(row)
    public = json.loads(row["public_test_cases"])
    (repo / "problem.md").write_text(f"# {row['question_title']}\n\n{row['question_content'].strip()}\n")
    (repo / "solution.py").write_text((row.get("starter_code") or "").rstrip() + "\n" if fn else "")
    (repo / "public_tests.json").write_text(json.dumps({"fn_name": fn, "tests": public}, indent=1))
    shutil.copy2(GRADER, repo / "run_examples.py")
    hidden = public + decode_private(row["private_test_cases"])
    (tdir / "hidden_tests.json").write_text(json.dumps({"fn_name": fn, "tests": hidden}))
    return tdir


def to_task(row: dict, tdir: Path) -> Task:
    return Task(
        task_id=f"lcb-{row['question_id']}",
        task_set="livecodebench",
        problem_statement=problem_statement(row),
        repo_dir=tdir / "repo",
        meta={
            "question_id": row["question_id"],
            "platform": row["platform"],
            "difficulty": row["difficulty"],
            "contest_date": row["contest_date"],
            "fn_name": fn_name(row),
            "hidden_tests_file": str(tdir / "hidden_tests.json"),
            "files_touched": ["solution.py"],
        },
    )


def load_problems(ids: list[str] | None = None) -> list[Task]:
    ids = ids or problem_ids()
    if not ids:
        raise ValueError("tasks/livecodebench/problem_ids.txt is empty. Run: uv run python scripts/livecodebench.py select")
    wanted, found = set(ids), {}
    for row in iter_rows():
        if row["question_id"] in wanted:
            tdir = DATA_DIR / "tasks" / row["question_id"]
            if not (tdir / "hidden_tests.json").exists():
                materialize(row)
            found[row["question_id"]] = to_task(row, tdir)
    missing = wanted - set(found)
    if missing:
        raise ValueError(f"problem ids not in {DATA_FILE}: {sorted(missing)}")
    return [found[i] for i in ids]
