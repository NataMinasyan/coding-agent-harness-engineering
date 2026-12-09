from paginate import Paginator


def test_partial_last_page_counts():
    p = Paginator(range(25), per_page=10)
    assert p.num_pages == 3 and list(p.page_range()) == [1, 2, 3]


def test_partial_last_page_contents():
    p = Paginator(range(25), per_page=10)
    last = p.page(3)
    assert last.items == [20, 21, 22, 23, 24] and last.start_index == 21 and not last.has_next
    assert p.page(2).has_next


def test_fewer_items_than_a_page():
    assert Paginator(range(3), per_page=10).num_pages == 1
