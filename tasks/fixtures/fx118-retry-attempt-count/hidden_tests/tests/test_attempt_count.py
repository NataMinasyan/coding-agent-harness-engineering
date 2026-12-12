import pytest

from retrykit.policy import RetryPolicy
from retrykit.retry import retry


class Flaky:
    def __init__(self, failures):
        self.failures = failures
        self.calls = 0

    def __call__(self):
        self.calls += 1
        if self.calls <= self.failures:
            raise RuntimeError("boom")
        return "ok"


def test_succeeds_on_the_last_allowed_attempt():
    f = Flaky(2)
    assert retry(f, RetryPolicy(3), sleep=lambda s: None) == "ok"
    assert f.calls == 3


def test_gives_up_after_exactly_max_attempts():
    f = Flaky(10)
    sleeps = []
    with pytest.raises(RuntimeError):
        retry(f, RetryPolicy(3), sleep=sleeps.append)
    assert f.calls == 3
    assert sleeps == [1.0, 2.0]
