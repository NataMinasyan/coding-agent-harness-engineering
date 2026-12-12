class PageNotFound(LookupError):
    def __init__(self, number):
        super().__init__(f"page {number} does not exist")
        self.number = number
