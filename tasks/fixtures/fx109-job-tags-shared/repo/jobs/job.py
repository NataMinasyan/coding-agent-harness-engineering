class Job:
    def __init__(self, name: str, priority: int = 0, tags: list[str] = []):
        self.name = name
        self.priority = priority
        self.tags = tags

    def tag(self, label: str) -> None:
        if label not in self.tags:
            self.tags.append(label)

    def untag(self, label: str) -> None:
        if label in self.tags:
            self.tags.remove(label)

    def __repr__(self):
        return f"Job({self.name!r}, priority={self.priority}, tags={self.tags})"
