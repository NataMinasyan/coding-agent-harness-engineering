import pytest

from versions import Version, latest, needs_upgrade, satisfies


def test_parse():
    v = Version("v1.4.2-beta.1")
    assert (v.major, v.minor, v.patch, v.prerelease) == (1, 4, 2, "beta.1")


def test_invalid():
    with pytest.raises(ValueError):
        Version("1.2")


def test_simple_ordering():
    assert Version("1.2.3") < Version("1.2.4") < Version("1.3.0") < Version("2.0.0")


def test_v_prefix_is_equal():
    assert Version("v1.2.3") == Version("1.2.3")


def test_satisfies():
    assert satisfies("1.4.0", ">=1.2.0, <2.0.0")
    assert not satisfies("2.1.0", ">=1.2.0, <2.0.0")


def test_bad_constraint():
    with pytest.raises(ValueError):
        satisfies("1.0.0", "~1.0")


def test_needs_upgrade_simple():
    assert needs_upgrade("1.2.0", ["1.2.0", "1.3.0"])
    assert not needs_upgrade("1.3.0", ["1.2.0", "1.3.0"])
    assert not needs_upgrade("1.3.0", [])
