import re

_TOKEN = re.compile(r"\s*(?:(\d+\.?\d*)|(.))")


def tokenize(text):
    """Turn '1 + 2*3' into [('num', 1.0), ('op', '+'), ('num', 2.0), ...]."""
    tokens = []
    for number, other in _TOKEN.findall(text.strip()):
        if number:
            tokens.append(("num", float(number)))
        elif other in "+-*/()":
            tokens.append(("op", other))
        else:
            raise ValueError(f"unexpected character: {other!r}")
    return tokens
