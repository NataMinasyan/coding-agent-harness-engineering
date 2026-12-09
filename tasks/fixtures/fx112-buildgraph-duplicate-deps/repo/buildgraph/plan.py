from buildgraph.graph import Graph


class CycleError(Exception):
    pass


def build_order(graph: Graph) -> list[str]:
    """Every target after its dependencies; ties broken alphabetically (Kahn's algorithm)."""
    remaining = {t: len(ds) for t, ds in graph.deps.items()}
    ready = sorted(t for t, n in remaining.items() if n == 0)
    order = []
    while ready:
        node = ready.pop(0)
        order.append(node)
        for target in graph.dependents(node):
            remaining[target] -= 1
            if remaining[target] == 0:
                ready.append(target)
                ready.sort()
    if len(order) != len(remaining):
        stuck = sorted(set(remaining) - set(order))
        raise CycleError("dependency cycle detected among: " + ", ".join(stuck))
    return order
