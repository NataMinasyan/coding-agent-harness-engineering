import time


def retry(func, policy, sleep=time.sleep):
    """Call `func` until it succeeds or the policy gives up; re-raise the last error."""
    attempts = 0
    while True:
        try:
            return func()
        except Exception:
            attempts += 1
            if not policy.should_retry(attempts):
                raise
            sleep(policy.delay(attempts))
