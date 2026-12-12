from timesheet.entries import parse_shift

WEEKLY_LIMIT = 40.0


def weekly_hours(lines: list[str]) -> float:
    return round(sum(parse_shift(line).minutes for line in lines) / 60, 2)


def overtime_hours(lines: list[str], limit: float = WEEKLY_LIMIT) -> float:
    return max(0.0, weekly_hours(lines) - limit)
