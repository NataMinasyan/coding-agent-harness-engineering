"""Read ledger exports: a header line, then date,description,category,amount."""

from decimal import Decimal, InvalidOperation

from ledger.models import Entry

FIELDS = ("date", "description", "category", "amount")


class LedgerError(ValueError):
    pass


def parse_line(line: str, lineno: int) -> Entry:
    parts = [p.strip() for p in line.split(",")]
    if len(parts) != len(FIELDS):
        raise LedgerError(f"line {lineno}: expected {len(FIELDS)} fields, got {len(parts)}")
    date, description, category, amount = parts
    try:
        value = Decimal(amount)
    except InvalidOperation:
        raise LedgerError(f"line {lineno}: bad amount {amount!r}") from None
    return Entry(date, description, category, value)


def parse_ledger(text: str) -> list[Entry]:
    lines = [line for line in text.splitlines() if line.strip()]
    if not lines:
        return []
    return [parse_line(line, n) for n, line in enumerate(lines[1:], start=2)]
