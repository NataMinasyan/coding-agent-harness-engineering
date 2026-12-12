from datetime import date

from booking.calendar import conflicts
from booking.models import Stay


class BookingConflict(Exception):
    pass


class Hotel:
    def __init__(self):
        self.stays: list[Stay] = []

    def available(self, room: int, start: date, end: date) -> bool:
        return not conflicts(Stay("?", room, start, end), self.stays)

    def book(self, guest: str, room: int, start: date, end: date) -> Stay:
        stay = Stay(guest, room, start, end)
        clash = conflicts(stay, self.stays)
        if clash:
            raise BookingConflict(f"room {room} is taken by {clash[0].guest}")
        self.stays.append(stay)
        return stay

    def occupancy(self, room: int) -> int:
        return sum(s.nights for s in self.stays if s.room == room)
