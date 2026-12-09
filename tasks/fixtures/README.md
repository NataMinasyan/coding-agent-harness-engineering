# Fixtures: hand-made repository tasks

We need at least 20 (no-Docker track). `fx000-example-word-count` is a worked example: copy it,
rename it `fx001-<short-name>`, and replace the contents. Examples (`example: true` in
`meta.yaml`) are excluded from experiments.

## One fixture = one folder

```
fx001-csv-header-off-by-one/
├── repo/              the buggy project exactly as the agent sees it (with its existing tests)
├── issue.md           the bug report the agent receives: symptom + how to reproduce,
│                      written like a user, NOT "edit line 12 of parser.py"
├── hidden_tests/      fail-to-pass tests, laid out like repo/ (e.g. hidden_tests/tests/test_x.py);
│                      copied over the repo only at evaluation time
├── tests.yaml         fail_to_pass and pass_to_pass pytest node ids
├── reference.patch    a known correct fix, `git diff` format, paths relative to repo/
└── meta.yaml          source, license, difficulty, files_touched (+ optional notes)
```

## Checklist for a good fixture

- [ ] Several files, so changing the wrong one is possible.
- [ ] The issue describes the symptom, not the location of the fix.
- [ ] Fail-to-pass tests fail before the fix and pass after it.
- [ ] Pass-to-pass tests are existing tests that a careless fix could break.
- [ ] Only the standard library and pytest (the agent's `.task-env` has nothing else).
- [ ] Public code only; `meta.yaml` records the source repo + commit and its licence.
- [ ] Parametrized test ids have no spaces (use `ids=[...]`): the evaluator reads ids up to the first space.
- [ ] `make validate-fixtures` prints `OK` for it.

## Fastest realistic source

Take a small, permissively licensed pure-Python project, find a bug-fix commit that added a
test, and check out the commit *before* the fix as `repo/`. The commit's new test becomes the
hidden test and its diff becomes `reference.patch` (drop the test part of the diff). Trim the
project to the files that matter.

## Making reference.patch

```bash
cp -R repo /tmp/fx && cd /tmp/fx && git init -q && git add -A && git commit -qm orig
# ...edit files to fix the bug...
git diff > <fixture>/reference.patch
```
