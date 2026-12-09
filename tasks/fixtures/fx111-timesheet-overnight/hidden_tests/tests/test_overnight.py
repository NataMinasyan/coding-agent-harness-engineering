from timesheet import overtime_hours, parse_shift, weekly_hours


def test_overnight_shift():
    assert parse_shift("Mon 22:00-06:00").hours == 8.0
    assert parse_shift("Fri 23:30-00:15").minutes == 45


def test_week_with_night_shifts():
    assert weekly_hours(["Mon 22:00-06:00", "Tue 09:00-17:00"]) == 16.0


def test_night_overtime():
    week = [f"{d} 20:00-07:00" for d in ("Mon", "Tue", "Wed", "Thu")]
    assert overtime_hours(week) == 4.0
