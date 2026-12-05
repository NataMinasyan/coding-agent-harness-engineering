"""Statistics over the words of a text."""

from collections import Counter

from textstats.tokenize import words


def word_count(text: str) -> int:
    return len(words(text))


def average_word_length(text: str) -> float:
    ws = words(text)
    if not ws:
        return 0.0
    return sum(len(w) for w in ws) / len(ws)


def most_common(text: str, n: int = 3) -> list[tuple[str, int]]:
    return Counter(words(text)).most_common(n)
