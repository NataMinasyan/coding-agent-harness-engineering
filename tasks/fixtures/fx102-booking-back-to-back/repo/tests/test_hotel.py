from datetime import date

import pytest

from booking import BookingConflict, Hotel, Stay


def d(day):
    return date(2026, 6, day)


def test_overlapping_stay_is_refused():
    h = Hotel()
    h.book("alice", 12, d(1), d(5))
    with pytest.raises(BookingConflict):
        h.book("bob", 12, d(4), d(8))


def test_same_dates_are_refused():
    h = Hotel()
    h.book("alice", 12, d(1), d(5))
    assert not h.available(12, d(1), d(5))


def test_stay_inside_another_is_refused():
    h = Hotel()
    h.book("alice", 12, d(1), d(10))
    assert not h.available(12, d(3), d(4))


def test_other_room_is_fine():
    h = Hotel()
    h.book("alice", 12, d(1), d(5))
    h.book("bob", 14, d(1), d(5))
    assert h.occupancy(12) == 4 and h.occupancy(14) == 4


def test_checkout_must_follow_checkin():
    with pytest.raises(ValueError):
        Stay("x", 1, d(5), d(5))
