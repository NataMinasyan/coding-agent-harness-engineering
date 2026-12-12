class RetryPolicy:
    def __init__(self, max_attempts, base_delay=1.0, factor=2.0):
        self.max_attempts = max_attempts
        self.base_delay = base_delay
        self.factor = factor

    def should_retry(self, attempts_made):
        """True if another attempt is allowed after `attempts_made` failed attempts."""
        return attempts_made < self.max_attempts - 1

    def delay(self, attempts_made):
        """Seconds to wait after the `attempts_made`-th failed attempt."""
        return self.base_delay * self.factor ** (attempts_made - 1)
