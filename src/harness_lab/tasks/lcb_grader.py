#!/usr/bin/env python
"""Run LiveCodeBench test cases against solution.py. Standard library only.

    python run_examples.py [TESTS_JSON] [--solution solution.py] [--json] [--timeout 6]

The same file grades the agent at evaluation time (hidden tests) and is copied into the agent's
workspace as run_examples.py (public examples only), so the agent tests against the real logic.

Reimplements the official grader (LiveCodeBench lcb_runner/evaluation/testing_util.py) as closely
as a subprocess-per-test design allows:
- the solution is prefixed with LCB's import block (typing, collections, math, ... are in scope);
- functional (LeetCode) tests: Solution().<fn_name>(*args), args = one JSON value per input line,
  tuple results become lists, then exact == with the JSON-decoded expected output (no tolerance);
- stdin tests: the solution runs as __main__ with the input on stdin; outputs are compared line by
  line after stripping, and a line that differs as text passes only if its whitespace-separated
  tokens are all decimals and equal as Decimal (no tolerance);
- 6 s per test; a crash, timeout or wrong answer fails the test.
Differences from the official grader: each test runs in its own process, and all tests run (the
official one stops at the first failure); "resolved" = all pass in both.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from decimal import Decimal, InvalidOperation
from pathlib import Path

IMPORT_BLOCK = """\
from string import *
from re import *
from datetime import *
from collections import *
from heapq import *
from bisect import *
from copy import *
from math import *
from random import *
from statistics import *
from itertools import *
from functools import *
from operator import *
from io import *
from sys import *
from json import *
from builtins import *
from typing import *
import string, re, datetime, collections, heapq, bisect, copy, math, random, statistics
import itertools, functools, operator, io, sys, json
sys.setrecursionlimit(50000)
"""

# Runs in the child process: argv = [solution_path, mode, fn_name]; stdin = test input (stdin mode)
# or {"args": [...], "expected": ...} (functional mode).
CHILD = r"""
import json, sys
path, mode, fn_name = sys.argv[1], sys.argv[2], sys.argv[3]
code = open(path, encoding="utf-8").read()
prefix = __IMPORT_BLOCK__
if mode == "stdin":
    exec(compile(prefix + "\n" + code, path, "exec"), {"__name__": "__main__"})
else:
    job = json.loads(sys.stdin.read())
    ns = {"__name__": "solution"}
    exec(compile(prefix + "\n" + code, path, "exec"), ns)
    obj = ns["Solution"]() if "class Solution" in code else None
    fn = getattr(obj, fn_name) if obj is not None else ns[fn_name]
    got = fn(*job["args"])
    if isinstance(got, tuple):
        got = list(got)
    ok = got == job["expected"]
    sys.stdout.write("\n__LCB_RESULT__" + json.dumps({"ok": ok, "got": repr(got)[:300]}))
"""


def stripped_lines(s: str) -> list[str]:
    return [line.strip() for line in s.strip().split("\n")]


def stdin_matches(got: str, expected: str) -> bool:
    a, b = stripped_lines(got), stripped_lines(expected)
    if len(a) != len(b):
        return False
    for x, y in zip(a, b):
        if x == y:
            continue
        try:
            if [Decimal(t) for t in x.split()] != [Decimal(t) for t in y.split()]:
                return False
        except InvalidOperation:
            return False
    return True


def run_one(solution: Path, test: dict, fn_name: str | None, timeout: float) -> dict:
    mode = "functional" if fn_name else "stdin"
    if mode == "functional":
        try:
            args = [json.loads(line) for line in test["input"].split("\n")]
            expected = json.loads(test["output"])
        except json.JSONDecodeError as e:
            return {"ok": False, "why": f"bad test case: {e}"}
        stdin = json.dumps({"args": args, "expected": expected})
    else:
        stdin = test["input"]
    child = CHILD.replace("__IMPORT_BLOCK__", repr(IMPORT_BLOCK))
    try:
        proc = subprocess.run([sys.executable, "-c", child, str(solution), mode, fn_name or ""],
                              input=stdin, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return {"ok": False, "why": f"timeout after {timeout}s"}
    if mode == "functional":
        out, _, result = proc.stdout.rpartition("\n__LCB_RESULT__")
        if proc.returncode != 0 or not result:
            return {"ok": False, "why": "error: " + proc.stderr.strip()[-500:]}
        r = json.loads(result)
        return {"ok": r["ok"], "why": "" if r["ok"] else f"expected {test['output'].strip()[:200]}, got {r['got']}"}
    if proc.returncode != 0:
        return {"ok": False, "why": "error: " + proc.stderr.strip()[-500:]}
    ok = stdin_matches(proc.stdout, test["output"])
    return {"ok": ok, "why": "" if ok else
            f"expected output:\n{test['output'].strip()[:300]}\ngot:\n{proc.stdout.strip()[:300]}"}


def grade(solution: Path, tests: list[dict], fn_name: str | None, timeout: float = 6.0) -> list[dict]:
    return [run_one(solution, t, fn_name, timeout) for t in tests]


def main(argv: list[str]) -> int:
    p = argparse.ArgumentParser(description="Run test cases against solution.py.")
    p.add_argument("tests", nargs="?", default="public_tests.json")
    p.add_argument("--solution", default="solution.py")
    p.add_argument("--json", action="store_true", help="machine-readable output (used by the evaluator)")
    p.add_argument("--timeout", type=float, default=6.0)
    a = p.parse_args(argv)
    spec = json.loads(Path(a.tests).read_text())
    results = grade(Path(a.solution), spec["tests"], spec.get("fn_name"), a.timeout)
    if a.json:
        print(json.dumps(results))
    else:
        for i, (t, r) in enumerate(zip(spec["tests"], results), 1):
            print(f"Example {i}: {'PASS' if r['ok'] else 'FAIL'}")
            if not r["ok"]:
                print(f"  input: {t['input'].strip()[:200]!r}\n  " + r["why"].replace("\n", "\n  "))
        print(f"{sum(r['ok'] for r in results)}/{len(results)} passed")
    return 0 if all(r["ok"] for r in results) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
