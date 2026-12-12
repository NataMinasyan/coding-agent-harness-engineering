import pytest

from timesheet import overtime_hours, parse_shift, weekly_hours


def test_day_shift():
    s = parse_shift("Mon 09:00-17:30")
    assert s.minutes == 510 and s.hours == 8.5


def test_week():
    week = [f"{d} 09:00-17:00" for d in ("Mon", "Tue", "Wed", "Thu", "Fri")]
    assert weekly_hours(week) == 40.0 and overtime_hours(week) == 0.0


def test_overtime():
    week = [f"{d} 08:00-18:00" for d in ("Mon", "Tue", "Wed", "Thu", "Fri")]
    assert overtime_hours(week) == 10.0


@pytest.mark.parametrize("bad", ["Mon 9-17", "Funday 09:00-17:00", "Mon 24:00-25:00", "Mon"],
                         ids=["no-minutes", "bad-day", "bad-hour", "no-span"])
def test_bad_input(bad):
    with pytest.raises(ValueError):
        parse_shift(bad)
