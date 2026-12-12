from wraplite.wrap import wrap


def test_wraps_on_word_boundaries():
    assert wrap("the quick brown fox", 10) == ["the quick", "brown fox"]


def test_empty_text_gives_no_lines():
    assert wrap("", 10) == []


def test_short_text_is_one_line():
    assert wrap("hello world", 20) == ["hello world"]


def test_long_word_is_split_into_pieces():
    assert wrap("abcdefghij", 5) == ["abcde", "fghij"]


def test_long_word_with_short_remainder():
    assert wrap("abcdefg", 5) == ["abcde", "fg"]
