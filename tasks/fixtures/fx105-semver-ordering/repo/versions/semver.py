import functools
import re

_VERSION = re.compile(r"^v?(\d+)\.(\d+)\.(\d+)(?:-([0-9A-Za-z.]+))?$")


@functools.total_ordering
class Version:
    """A semantic version such as 1.4.2 or 2.0.0-rc.1 (a leading "v" is allowed)."""

    def __init__(self, text: str):
        m = _VERSION.match(text.strip())
        if not m:
            raise ValueError(f"not a version: {text!r}")
        self.text = text.strip().lstrip("v")
        self.major, self.minor, self.patch = (int(g) for g in m.groups()[:3])
        self.prerelease = m.group(4)

    def _key(self):
        return self.text

    def __eq__(self, other):
        if not isinstance(other, Version):
            return NotImplemented
        return self._key() == other._key()

    def __lt__(self, other):
        if not isinstance(other, Version):
            return NotImplemented
        return self._key() < other._key()

    def __hash__(self):
        return hash(self._key())

    def __repr__(self):
        return f"Version({self.text!r})"
