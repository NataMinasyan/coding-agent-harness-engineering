from textstats import average_word_length, most_common, word_count


def test_word_count_simple():
    assert word_count("the quick brown fox") == 4


def test_punctuation_is_stripped():
    assert most_common("Hello, hello! world.", 1) == [("hello", 2)]


def test_average_word_length():
    assert average_word_length("ab abcd") == 3.0


def test_empty_text():
    assert average_word_length("") == 0.0
