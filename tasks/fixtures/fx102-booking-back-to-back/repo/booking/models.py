from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class Stay:
    guest: str
    room: int
    start: date  # check-in day
    end: date    # check-out day (the guest does not sleep there that night)

    def __post_init__(self):
        if self.end <= self.start:
            raise ValueError("check-out must be after check-in")

    @property
    def nights(self) -> int:
        return (self.end - self.start).days
