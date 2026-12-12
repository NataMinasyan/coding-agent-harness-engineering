from datetime import date

from booking import Hotel


def d(day):
    return date(2026, 6, day)


def test_book_on_checkout_day():
    h = Hotel()
    h.book("alice", 12, d(1), d(5))
    h.book("bob", 12, d(5), d(8))
    assert h.occupancy(12) == 7


def test_book_ending_on_checkin_day():
    h = Hotel()
    h.book("bob", 12, d(5), d(8))
    h.book("alice", 12, d(1), d(5))
    assert len(h.stays) == 2


def test_available_on_checkout_day():
    h = Hotel()
    h.book("alice", 12, d(1), d(5))
    assert h.available(12, d(5), d(8))
