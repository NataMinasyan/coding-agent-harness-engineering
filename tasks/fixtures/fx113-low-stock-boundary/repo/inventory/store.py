class Inventory:
    def __init__(self):
        self._items = {}

    def add(self, name, qty, reorder_level=5):
        if name in self._items:
            self._items[name]["qty"] += qty
        else:
            self._items[name] = {"qty": qty, "reorder_level": reorder_level}

    def remove(self, name, qty):
        self._items[name]["qty"] -= qty

    def low_stock(self):
        return sorted(
            n for n, i in self._items.items() if i["qty"] < i["reorder_level"]
        )
        