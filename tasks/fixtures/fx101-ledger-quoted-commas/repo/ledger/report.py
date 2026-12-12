from collections import defaultdict
from decimal import Decimal


def totals_by_category(entries) -> dict[str, Decimal]:
    totals: dict[str, Decimal] = defaultdict(Decimal)
    for e in entries:
        totals[e.category] += e.amount
    return dict(sorted(totals.items()))


def format_report(entries) -> str:
    return "\n".join(f"{cat}: {total:.2f}" for cat, total in totals_by_category(entries).items())
