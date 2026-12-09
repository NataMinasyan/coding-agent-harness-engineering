Markdown tables break when a cell contains "|"

We render command-line options into a Markdown table. A cell like `a|b` adds an extra column when
GitHub renders the table:

```python
>>> from mdtable import render
>>> print(render(["flag", "meaning"], [["-o", "out|err"]]))
| flag | meaning |
| ---- | ------- |
| -o   | out|err |
```

The pipe inside a cell should be escaped as `\|` (that's what GitHub expects), and the columns
should still line up after escaping. Headers can contain pipes too.
