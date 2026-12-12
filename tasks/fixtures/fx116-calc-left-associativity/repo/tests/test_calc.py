import pytest

from calc.evaluate import evaluate


def test_addition():
    assert evaluate("1 + 2") == 3


def test_precedence():
    assert evaluate("1 + 2 * 3") == 7


def test_parentheses():
    assert evaluate("(1 + 2) * 3") == 9


def test_division_chain():
    assert evaluate("8 / 4 / 2") == 1


def test_simple_subtraction():
    assert evaluate("10 - 4") == 6


def test_unary_minus():
    assert evaluate("-3 + 5") == 2


def test_bad_character():
    with pytest.raises(ValueError):
        evaluate("2 $ 3")
