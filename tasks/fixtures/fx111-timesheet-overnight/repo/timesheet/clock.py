import re

_TIME = re.compile(r"^([01]\d|2[0-3]):([0-5]\d)$")


def to_minutes(hhmm: str) -> int:
    """'09:30' -> 570 (minutes since midnight)."""
    m = _TIME.match(hhmm.strip())
    if not m:
        raise ValueError(f"bad time: {hhmm!r}")
    return int(m.group(1)) * 60 + int(m.group(2))
