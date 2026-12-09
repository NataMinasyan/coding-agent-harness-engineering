from buildgraph.graph import Graph


class BuildFileError(ValueError):
    pass


def load(text: str) -> Graph:
    groups: dict[str, list[str]] = {}
    rules: list[tuple[str, list[str]]] = []
    for n, raw in enumerate(text.splitlines(), 1):
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        if ":" not in line:
            raise BuildFileError(f"line {n}: expected 'target: deps'")
        name, _, rest = line.partition(":")
        name, items = name.strip(), rest.split()
        if name.startswith("@"):
            groups[name] = items
        else:
            rules.append((name, items))

    graph = Graph()
    for target, items in rules:
        deps = []
        for item in items:
            if item.startswith("@"):
                if item not in groups:
                    raise BuildFileError(f"unknown group {item}")
                deps.extend(groups[item])
            else:
                deps.append(item)
        graph.add(target, deps)
    return graph
