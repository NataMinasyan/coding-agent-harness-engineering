class Graph:
    """Targets and what each one depends on."""

    def __init__(self):
        self.deps: dict[str, list[str]] = {}

    def add(self, target: str, deps=()) -> None:
        self.deps.setdefault(target, [])
        for dep in deps:
            self.deps[target].append(dep)
            self.deps.setdefault(dep, [])

    def dependents(self, node: str) -> list[str]:
        """Targets that depend directly on `node`."""
        return [t for t, ds in self.deps.items() if node in ds]

    def __contains__(self, node: str) -> bool:
        return node in self.deps
