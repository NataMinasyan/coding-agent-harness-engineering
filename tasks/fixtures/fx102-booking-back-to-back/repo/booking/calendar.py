"""Date logic for stays."""

from booking.models import Stay


def overlaps(a: Stay, b: Stay) -> bool:
    """True if the two stays are in the same room and share at least one night."""
    return a.room == b.room and a.start <= b.end and b.start <= a.end


def conflicts(stay: Stay, existing: list[Stay]) -> list[Stay]:
    return [other for other in existing if overlaps(stay, other)]
