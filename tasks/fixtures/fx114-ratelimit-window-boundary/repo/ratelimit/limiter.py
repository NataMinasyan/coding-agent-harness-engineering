from collections import defaultdict, deque

from ratelimit.window import is_expired


class RateLimiter:
    """Allow at most `max_calls` calls per `period` seconds for each key."""

    def __init__(self, max_calls, period, clock):
        self.max_calls = max_calls
        self.period = period
        self.clock = clock
        self._calls = defaultdict(deque)

    def allow(self, key):
        now = self.clock()
        calls = self._calls[key]
        while calls and is_expired(calls[0], now, self.period):
            calls.popleft()
        if len(calls) >= self.max_calls:
            return False
        calls.append(now)
        return True
