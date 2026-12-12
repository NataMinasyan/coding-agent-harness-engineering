import operator
import re

from versions.semver import Version

_OPS = {">=": operator.ge, "<=": operator.le, ">": operator.gt, "<": operator.lt, "==": operator.eq}
_CONSTRAINT = re.compile(r"^(>=|<=|>|<|==)\s*(\S+)$")


def satisfies(version: str, constraint: str) -> bool:
    """`constraint` is one or more comma-separated clauses, e.g. ">=1.2.0, <2.0.0"."""
    v = Version(version)
    for clause in constraint.split(","):
        m = _CONSTRAINT.match(clause.strip())
        if not m:
            raise ValueError(f"bad constraint: {clause!r}")
        op, target = m.groups()
        if not _OPS[op](v, Version(target)):
            return False
    return True
