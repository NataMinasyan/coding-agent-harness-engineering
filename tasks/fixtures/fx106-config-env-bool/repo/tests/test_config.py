import pytest

from appconfig import load


def test_defaults():
    assert load({}) == {"debug": False, "port": 8080, "workers": 2, "log_level": "info", "metrics": True}


def test_int_override():
    assert load({"APP_PORT": "9000", "APP_WORKERS": "8"})["port"] == 9000


def test_string_override():
    assert load({"APP_LOG_LEVEL": "debug"})["log_level"] == "debug"


@pytest.mark.parametrize("raw", ["1", "true", "True", "yes", "ON"])
def test_bool_override_true(raw):
    assert load({"APP_DEBUG": raw})["debug"] is True


def test_bad_int_raises():
    with pytest.raises(ValueError):
        load({"APP_PORT": "eighty"})


def test_unrelated_variables_ignored():
    assert load({"HOME": "/root", "DEBUG": "1"})["debug"] is False
