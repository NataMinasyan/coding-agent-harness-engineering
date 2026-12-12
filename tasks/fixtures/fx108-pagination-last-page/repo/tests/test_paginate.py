import pytest

from paginate import PageNotFound, Paginator


def test_exact_pages():
    p = Paginator(range(20), per_page=10)
    assert p.num_pages == 2 and list(p.page_range()) == [1, 2]


def test_page_contents():
    page = Paginator(range(20), per_page=10).page(2)
    assert page.items == list(range(10, 20)) and page.start_index == 11
    assert page.has_previous and not page.has_next


def test_page_out_of_range():
    p = Paginator(range(20), per_page=10)
    with pytest.raises(PageNotFound):
        p.page(3)
    with pytest.raises(PageNotFound):
        p.page(0)


def test_empty():
    assert Paginator([], per_page=10).num_pages == 0


def test_bad_per_page():
    with pytest.raises(ValueError):
        Paginator([1], per_page=0)
