from decimal import Decimal

import pytest

from invoicing import Invoice, split_evenly, to_money


def test_to_money_rounds_half_up():
    assert to_money("2.675") == Decimal("2.68")
    assert to_money(3) == Decimal("3.00")


def test_even_split():
    assert split_evenly("90.00", 3) == [Decimal("30.00")] * 3


def test_single_person_pays_all():
    assert split_evenly("12.34", 1) == [Decimal("12.34")]


def test_no_people():
    with pytest.raises(ValueError):
        split_evenly("10", 0)


def test_invoice_total_with_tax():
    inv = Invoice(tax_rate=Decimal("0.10"))
    inv.add("widget", 2, "10.00")
    inv.add("gadget", 1, "5.50")
    assert inv.subtotal == Decimal("25.50")
    assert inv.total == Decimal("28.05")
