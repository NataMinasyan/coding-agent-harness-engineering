def low_stock_report(inv):
    names = inv.low_stock()
    if not names:
        return "All items sufficiently stocked."
    return "Reorder needed: " + ", ".join(names)