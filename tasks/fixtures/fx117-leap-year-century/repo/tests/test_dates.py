from datetime import date

from caltools.dates import add_months


def test_simple_month():
    assert add_months(date(2024, 1, 15), 1) == date(2024, 2, 15)


def test_year_rollover():
    assert add_months(date(2023, 11, 10), 3) == date(2024, 2, 10)


def test_clamps_to_short_month():
    assert add_months(date(2023, 1, 31), 1) == date(2023, 2, 28)


def test_clamps_in_leap_year():
    assert add_months(date(2024, 1, 31), 1) == date(2024, 2, 29)


def test_negative_months():
    assert add_months(date(2024, 3, 31), -1) == date(2024, 2, 29)


def test_1900_is_not_a_leap_year():
    assert add_months(date(1900, 1, 31), 1) == date(1900, 2, 28)
