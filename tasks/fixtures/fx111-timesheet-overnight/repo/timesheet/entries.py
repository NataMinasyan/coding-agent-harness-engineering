from dataclasses import dataclass

from timesheet.clock import to_minutes

DAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")


@dataclass(frozen=True)
class Shift:
    day: str
    start: int  # minutes since midnight
    end: int

    @property
    def minutes(self) -> int:
        return self.end - self.start

    @property
    def hours(self) -> float:
        return round(self.minutes / 60, 2)


def parse_shift(text: str) -> Shift:
    """'Mon 09:00-17:00' -> Shift."""
    try:
        day, span = text.split()
        start, end = span.split("-")
    except ValueError:
        raise ValueError(f"bad shift: {text!r}") from None
    if day not in DAYS:
        raise ValueError(f"bad day: {day!r}")
    return Shift(day, to_minutes(start), to_minutes(end))
