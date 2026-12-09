from blog import Post, post_url, slugify


def test_accents_are_transliterated():
    assert slugify("Café Olé") == "cafe-ole"
    assert slugify("Crème brûlée") == "creme-brulee"
    assert slugify("Ñandú") == "nandu"


def test_post_url_with_accents():
    assert post_url(Post("Café Olé", "..."), 2026) == "/2026/cafe-ole/"
