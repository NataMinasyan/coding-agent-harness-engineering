from datetime import date

from caltools.calendar_utils import days_in_month


def add_months(d, months):
    """Return `d` moved by `months` months; the day is clamped to the end of the target month."""
    index = d.year * 12 + (d.month - 1) + months
    year, month = divmod(index, 12)
    month += 1
    day = min(d.day, days_in_month(year, month))
    return date(year, month, day)
