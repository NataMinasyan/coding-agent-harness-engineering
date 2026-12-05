from textstats import average_word_length, word_count


def test_repeated_spaces_are_not_words():
    assert word_count("hello  world") == 2


def test_newlines_and_tabs_separate_words():
    assert word_count("one\ntwo\tthree") == 3


def test_lone_punctuation_is_not_a_word():
    assert word_count("wait ... what?") == 2


def test_average_ignores_blank_tokens():
    assert average_word_length("ab   abcd") == 3.0
