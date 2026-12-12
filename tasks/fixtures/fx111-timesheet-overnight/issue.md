Night shifts count as negative hours

Our night staff work 22:00-06:00. Their weekly report shows -16 hours for each night shift and
they are never flagged for overtime:

```python
>>> from timesheet import parse_shift, weekly_hours
>>> parse_shift("Mon 22:00-06:00").hours
-16.0
>>> weekly_hours(["Mon 22:00-06:00", "Tue 09:00-17:00"])
-8.0
```

A shift that ends earlier on the clock than it started ends the next morning; 22:00-06:00 is
8 hours.
