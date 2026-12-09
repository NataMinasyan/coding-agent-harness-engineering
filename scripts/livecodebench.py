"""LiveCodeBench data: download, select, check.

    uv run python scripts/livecodebench.py fetch     # download test6.jsonl into cache/ (~134 MB)
    uv run python scripts/livecodebench.py select    # apply window.yaml, (re)write problem_ids.txt
    uv run python scripts/livecodebench.py stats     # what the frozen list contains
"""

from __future__ import annotations

import collections
import sys
from datetime import date

from harness_lab.tasks.livecodebench import LCB_DIR, fetch, iter_rows, problem_ids, select, window


def main(argv: list[str]) -> int:
    cmd = argv[0] if argv else "stats"
    if cmd == "fetch":
        print(fetch(force="--force" in argv))
    elif cmd == "select":
        ids = select()
        w = window()
        header = (f"# Frozen LiveCodeBench problem list: {len(ids)} ids, selected {date.today()} from window.yaml\n"
                  f"# (release_v6, {w['release_date_from']} .. {w['release_date_to']}, "
                  f"filters {w.get('filters')}). Do not edit by hand once experiments start.\n")
        (LCB_DIR / "problem_ids.txt").write_text(header + "\n".join(ids) + "\n")
        print(f"wrote {len(ids)} ids to {LCB_DIR / 'problem_ids.txt'}")
    elif cmd == "stats":
        ids = set(problem_ids())
        rows = [r for r in iter_rows() if r["question_id"] in ids]
        for key in ("platform", "difficulty"):
            print(key, dict(collections.Counter(r[key] for r in rows)))
        print("month", dict(sorted(collections.Counter(r["contest_date"][:7] for r in rows).items())))
        print("functional", sum('"func_name"' in r["metadata"] for r in rows), "of", len(rows))
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
