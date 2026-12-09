from decimal import Decimal

import pytest

from ledger import LedgerError, format_report, parse_ledger, totals_by_category

TEXT = """date,description,category,amount
2026-01-02,Coffee,food,3.20
2026-01-02,Bus ticket,transport,2.00
2026-01-03,Sandwich,food,6.80
"""


def test_parse_simple():
    entries = parse_ledger(TEXT)
    assert len(entries) == 3
    assert entries[0].description == "Coffee" and entries[0].amount == Decimal("3.20")


def test_totals():
    assert totals_by_category(parse_ledger(TEXT)) == {"food": Decimal("10.00"), "transport": Decimal("2.00")}


def test_report():
    assert format_report(parse_ledger(TEXT)) == "food: 10.00\ntransport: 2.00"


def test_bad_amount_is_reported():
    with pytest.raises(LedgerError, match="line 2"):
        parse_ledger("date,description,category,amount\n2026-01-02,Coffee,food,abc\n")


def test_too_many_fields_is_reported():
    with pytest.raises(LedgerError, match="expected 4 fields, got 5"):
        parse_ledger("date,description,category,amount\n2026-01-02,Coffee,food,3.20,extra\n")


def test_empty_input():
    assert parse_ledger("") == []
