import pytest

from appconfig import load


@pytest.mark.parametrize("raw", ["false", "False", "FALSE", "0", "no", "off"])
def test_false_spellings(raw):
    assert load({"APP_DEBUG": raw})["debug"] is False


def test_turning_off_a_true_default():
    assert load({"APP_METRICS": "false"})["metrics"] is False
