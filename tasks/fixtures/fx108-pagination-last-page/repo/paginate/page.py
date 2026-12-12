class Page:
    def __init__(self, items, number, paginator):
        self.items = items
        self.number = number
        self.paginator = paginator

    @property
    def has_next(self) -> bool:
        return self.number < self.paginator.num_pages

    @property
    def has_previous(self) -> bool:
        return self.number > 1

    @property
    def start_index(self) -> int:
        """1-based index of the first item on this page (0 if the page is empty)."""
        if not self.items:
            return 0
        return (self.number - 1) * self.paginator.per_page + 1

    def __len__(self):
        return len(self.items)
