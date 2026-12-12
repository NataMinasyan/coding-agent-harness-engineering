from ratelimit.limiter import RateLimiter


class Clock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now


def make(max_calls, period):
    clock = Clock()
    return RateLimiter(max_calls, period, clock), clock


def test_call_allowed_exactly_one_period_later():
    limiter, clock = make(1, 10)
    assert limiter.allow("u") is True
    clock.now = 10
    assert limiter.allow("u") is True


def test_window_slides_at_the_boundary():
    limiter, clock = make(2, 10)
    clock.now = 0
    assert limiter.allow("u") is True
    clock.now = 5
    assert limiter.allow("u") is True
    clock.now = 10
    assert limiter.allow("u") is True
    assert limiter.allow("u") is False
    clock.now = 15
    assert limiter.allow("u") is True
