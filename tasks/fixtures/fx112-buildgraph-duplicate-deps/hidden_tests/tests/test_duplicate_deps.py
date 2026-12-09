import pytest

from buildgraph import CycleError, build_order, load

BUILD = """
@core: utils log
utils:
log:
app: @core utils
"""


def test_dependency_repeated_through_group():
    assert build_order(load(BUILD)) == ["log", "utils", "app"]


def test_dependency_listed_twice():
    assert build_order(load("app: lib lib\nlib:\n")) == ["lib", "app"]

