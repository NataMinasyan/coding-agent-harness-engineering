from decimal import Decimal

import pytest

from invoicing import Invoice, split_evenly


def test_hundred_three_ways():
    assert split_evenly("100.00", 3) == [Decimal("33.34"), Decimal("33.33"), Decimal("33.33")]


def test_two_hundred_three_ways():
    assert split_evenly("200.00", 3) == [Decimal("66.67"), Decimal("66.67"), Decimal("66.66")]


@pytest.mark.parametrize("total,people", [("10.00", 7), ("0.05", 3), ("1234.56", 11), ("99.99", 4)])
def test_shares_add_up(total, people):
    shares = split_evenly(total, people)
    assert sum(shares) == Decimal(total)
    assert max(shares) - min(shares) <= Decimal("0.01")
    assert shares == sorted(shares, reverse=True)


def test_invoice_shares_add_up():
    inv = Invoice()
    inv.add("dinner", 1, "100.00")
    assert sum(inv.shares(3)) == inv.total
