"""Split text into words."""

import string

_STRIP = string.punctuation + "“”‘’"


def words(text: str) -> list[str]:
    """Lower-cased words of `text`, with surrounding punctuation removed."""
    return [token.strip(_STRIP).lower() for token in text.split(" ")]
