from paginate.errors import PageNotFound
from paginate.page import Page


class Paginator:
    def __init__(self, items, per_page: int = 10):
        if per_page < 1:
            raise ValueError("per_page must be at least 1")
        self.items = list(items)
        self.per_page = per_page

    @property
    def count(self) -> int:
        return len(self.items)

    @property
    def num_pages(self) -> int:
        return self.count // self.per_page

    def page(self, number: int) -> Page:
        if number < 1 or number > self.num_pages:
            raise PageNotFound(number)
        start = (number - 1) * self.per_page
        return Page(self.items[start:start + self.per_page], number, self)

    def page_range(self) -> range:
        return range(1, self.num_pages + 1)
