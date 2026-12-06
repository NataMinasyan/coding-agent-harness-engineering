from inventory.store import Inventory
from inventory.report import low_stock_report


def test_add_accumulates():
    inv = Inventory()
    inv.add("bolt", 3)
    inv.add("bolt", 4)
    assert inv._items["bolt"]["qty"] == 7


def test_low_stock_below_level():
    inv = Inventory()
    inv.add("bolt", 2, reorder_level=5)
    assert inv.low_stock() == ["bolt"]


def test_report_all_ok():
    inv = Inventory()
    inv.add("nut", 50)
    assert low_stock_report(inv) == "All items sufficiently stocked."