from dataclasses import dataclass, field
from decimal import Decimal

from invoicing.money import to_money
from invoicing.split import split_evenly


@dataclass
class Line:
    description: str
    quantity: int
    unit_price: Decimal

    @property
    def amount(self) -> Decimal:
        return to_money(self.unit_price * self.quantity)


@dataclass
class Invoice:
    lines: list[Line] = field(default_factory=list)
    tax_rate: Decimal = Decimal("0")

    def add(self, description: str, quantity: int, unit_price) -> None:
        self.lines.append(Line(description, quantity, to_money(unit_price)))

    @property
    def subtotal(self) -> Decimal:
        return sum((line.amount for line in self.lines), Decimal("0.00"))

    @property
    def total(self) -> Decimal:
        return to_money(self.subtotal * (1 + self.tax_rate))

    def shares(self, people: int) -> list[Decimal]:
        return split_evenly(self.total, people)
