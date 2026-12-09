Can't book a room for the day another guest checks out

Room 12 is booked from June 1 to June 5 (check-out on the morning of the 5th). Booking the same
room from June 5 to June 8 is refused:

```python
>>> from datetime import date
>>> from booking import Hotel
>>> h = Hotel()
>>> h.book("alice", 12, date(2026, 6, 1), date(2026, 6, 5))
>>> h.book("bob", 12, date(2026, 6, 5), date(2026, 6, 8))
booking.hotel.BookingConflict: room 12 is taken by alice
```

`h.available(12, date(2026, 6, 5), date(2026, 6, 8))` also says False. Back-to-back stays are
normal in a hotel; only stays that share a night should conflict.
