from wraplite.split import chunk_word
from wraplite.wrap import wrap


def test_long_word_keeps_its_last_character():
    assert "".join(wrap("abcdefghijk", 5)) == "abcdefghijk"


def test_long_word_between_other_words():
    assert wrap("see abcdefghijk now", 5) == ["see", "abcde", "fghij", "k now"]


def test_chunk_word_remainder_of_one():
    assert chunk_word("abcdef", 5) == ["abcde", "f"]
