from decimal import Decimal

from invoicing.money import to_money


def split_evenly(total, people: int) -> list[Decimal]:
    """Split `total` between `people` as evenly as possible."""
    if people < 1:
        raise ValueError("need at least one person")
    total = to_money(total)
    share = to_money(total / people)
    return [share] * people
