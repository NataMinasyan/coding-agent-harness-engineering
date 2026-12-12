from inventory.store import Inventory
from inventory.report import low_stock_report


def test_item_at_reorder_level_is_low():
    inv = Inventory()
    inv.add("nut", 5, reorder_level=5)
    assert inv.low_stock() == ["nut"]


def test_report_lists_item_at_level():
    inv = Inventory()
    inv.add("nut", 5, reorder_level=5)
    assert low_stock_report(inv) == "Reorder needed: nut"