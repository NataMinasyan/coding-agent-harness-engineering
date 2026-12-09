def coerce(value: str, like):
    """Convert an environment variable string to the type of the default value `like`."""
    if isinstance(like, bool):  # before int: bool is a subclass of int
        return bool(value)
    if isinstance(like, int):
        return int(value)
    return value
