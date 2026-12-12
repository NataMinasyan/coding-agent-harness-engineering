import pytest

from buildgraph import CycleError, Graph, build_order, load
from buildgraph.loader import BuildFileError


def test_simple_order():
    assert build_order(load("app: lib\nlib: base\nbase:\n")) == ["base", "lib", "app"]


def test_diamond():
    g = load("app: left right\nleft: base\nright: base\n")
    assert build_order(g) == ["base", "left", "right", "app"]


def test_groups_expand():
    g = load("@core: utils log\napp: @core\n")
    assert g.deps["app"] == ["utils", "log"]
    assert build_order(g) == ["log", "utils", "app"]


def test_real_cycle_is_reported():
    with pytest.raises(CycleError, match="a, b"):
        build_order(load("a: b\nb: a\n"))


def test_cycle_with_repeated_dependency_is_reported():
    with pytest.raises(CycleError):
        build_order(load("a: b b\nb: a\n"))


def test_unknown_group():
    with pytest.raises(BuildFileError):
        load("app: @nope\n")


def test_dependents():
    g = Graph()
    g.add("app", ["lib"])
    g.add("cli", ["lib"])
    assert g.dependents("lib") == ["app", "cli"]
