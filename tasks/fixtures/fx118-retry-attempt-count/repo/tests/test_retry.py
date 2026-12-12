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


def test_returns_value_on_first_try():
    f = Flaky(0)
    assert retry(f, RetryPolicy(3), sleep=lambda s: None) == "ok"
    assert f.calls == 1


def test_retries_after_a_failure():
    f = Flaky(1)
    sleeps = []
    assert retry(f, RetryPolicy(3), sleep=sleeps.append) == "ok"
    assert sleeps == [1.0]


def test_single_attempt_policy_does_not_retry():
    f = Flaky(5)
    with pytest.raises(RuntimeError):
        retry(f, RetryPolicy(1), sleep=lambda s: None)
    assert f.calls == 1


def test_delay_grows_by_the_factor():
    policy = RetryPolicy(5, base_delay=0.5, factor=3)
    assert policy.delay(1) == 0.5
    assert policy.delay(3) == 4.5
