from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True)
class Entry:
    date: str
    description: str
    category: str
    amount: Decimal
