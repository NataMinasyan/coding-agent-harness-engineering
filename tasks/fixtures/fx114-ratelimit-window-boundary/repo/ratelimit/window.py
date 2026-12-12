def is_expired(timestamp, now, period):
    """True when a call made at `timestamp` no longer counts against the limit."""
    return now - timestamp > period
