from ratelimit.limiter import RateLimiter


class Clock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now


def make(max_calls=3, period=10):
    clock = Clock()
    return RateLimiter(max_calls, period, clock), clock


def test_allows_up_to_the_limit():
    limiter, _ = make()
    assert [limiter.allow("u") for _ in range(3)] == [True, True, True]


def test_blocks_over_the_limit():
    limiter, _ = make()
    for _ in range(3):
        limiter.allow("u")
    assert limiter.allow("u") is False


def test_keys_are_independent():
    limiter, _ = make(max_calls=1)
    assert limiter.allow("a") is True
    assert limiter.allow("b") is True


def test_allows_again_after_the_period():
    limiter, clock = make(max_calls=1)
    assert limiter.allow("u") is True
    clock.now = 5
    assert limiter.allow("u") is False
    clock.now = 11
    assert limiter.allow("u") is True
