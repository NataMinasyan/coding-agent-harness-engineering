def apply_percent(amount_cents, percent):
    """Return `percent` % of `amount_cents` as whole cents."""
    return int(amount_cents * percent / 100)
