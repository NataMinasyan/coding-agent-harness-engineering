from blog import Post, post_url, slugify, unique_slug


def test_basic_slug():
    assert slugify("Hello World") == "hello-world"


def test_punctuation_collapses():
    assert slugify("  What?! A -- title...  ") == "what-a-title"


def test_max_length_no_trailing_dash():
    assert slugify("word " * 30, max_length=12) == "word-word-wo"
    assert not slugify("ab cd", max_length=3).endswith("-")


def test_post_url():
    assert post_url(Post("My First Post", "hi"), 2026) == "/2026/my-first-post/"


def test_unique_slug():
    assert unique_slug("Hello", {"hello", "hello-2"}) == "hello-3"


def test_summary():
    assert Post("t", "First para.\n\nSecond.").summary == "First para."
