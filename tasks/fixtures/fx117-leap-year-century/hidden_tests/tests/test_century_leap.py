from datetime import date

from caltools.dates import add_months


def test_year_2000_is_a_leap_year():
    assert add_months(date(2000, 1, 31), 1) == date(2000, 2, 29)


def test_crossing_into_2000():
    assert add_months(date(1999, 12, 31), 2) == date(2000, 2, 29)
