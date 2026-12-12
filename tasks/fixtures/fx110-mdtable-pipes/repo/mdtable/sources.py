import csv
import io

from mdtable.render import render


def from_dicts(records: list[dict], columns: list[str] | None = None) -> str:
    columns = columns or list(records[0]) if records else (columns or [])
    return render(columns, [[r.get(c) for c in columns] for r in records])


def from_csv(text: str) -> str:
    rows = list(csv.reader(io.StringIO(text)))
    return render(rows[0], rows[1:])
