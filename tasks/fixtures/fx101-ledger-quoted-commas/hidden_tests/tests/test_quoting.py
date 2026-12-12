from decimal import Decimal

from ledger import parse_ledger, totals_by_category

HEADER = "date,description,category,amount\n"


def test_quoted_comma_in_description():
    (e,) = parse_ledger(HEADER + '2026-01-03,"Lunch, team",food,42.50\n')
    assert e.description == "Lunch, team" and e.category == "food" and e.amount == Decimal("42.50")


def test_doubled_quotes_inside_quoted_field():
    (e,) = parse_ledger(HEADER + '2026-01-04,"Book ""Dune"", paperback",books,9.99\n')
    assert e.description == 'Book "Dune", paperback'


def test_totals_with_quoted_rows():
    text = HEADER + '2026-01-03,"Lunch, team",food,42.50\n2026-01-04,Coffee,food,2.50\n'
    assert totals_by_category(parse_ledger(text)) == {"food": Decimal("45.00")}
