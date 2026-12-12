from cart.pricing import apply_percent


class Cart:
    def __init__(self):
        self.items = []  # (name, unit_cents, quantity)
        self.coupon_percent = 0

    def add(self, name, unit_cents, quantity=1):
        self.items.append((name, unit_cents, quantity))

    def apply_coupon(self, percent):
        self.coupon_percent = percent

    def subtotal(self):
        return sum(unit * qty for _, unit, qty in self.items)

    def discount(self):
        return sum(apply_percent(unit * qty, self.coupon_percent) for _, unit, qty in self.items)

    def total(self):
        return self.subtotal() - self.discount()
