from calc.evaluate import evaluate


def test_subtraction_is_left_associative():
    assert evaluate("10 - 2 - 3") == 5


def test_mixed_add_and_subtract():
    assert evaluate("1 - 2 + 3") == 2


def test_long_chain():
    assert evaluate("100 - 10 - 20 - 30") == 40
