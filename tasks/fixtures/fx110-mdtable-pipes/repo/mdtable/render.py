from mdtable.align import pad, rule


def _cell(value) -> str:
    return "" if value is None else str(value).replace("\n", " ")


def render(headers, rows, align=None) -> str:
    """Render a Markdown table. `align` is a list of "left" | "right" | "center" per column."""
    heads = [_cell(h) for h in headers]
    body = [[_cell(v) for v in row] for row in rows]
    for row in body:
        if len(row) != len(heads):
            raise ValueError(f"row has {len(row)} cells, expected {len(heads)}")
    align = align or ["left"] * len(heads)
    widths = [max([3, len(h)] + [len(row[i]) for row in body]) for i, h in enumerate(heads)]

    def line(cells):
        return "| " + " | ".join(pad(c, w, a) for c, w, a in zip(cells, widths, align)) + " |"

    out = [line(heads), "| " + " | ".join(rule(w, a) for w, a in zip(widths, align)) + " |"]
    out += [line(row) for row in body]
    return "\n".join(out)
