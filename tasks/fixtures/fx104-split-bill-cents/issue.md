Splitting a bill loses or invents cents

Splitting $100.00 between three people gives everyone $33.33, so we collect $99.99. Splitting
$200.00 three ways gives $66.67 each, so we collect $200.01.

```python
>>> from invoicing import split_evenly
>>> split_evenly("100.00", 3)
[Decimal('33.33'), Decimal('33.33'), Decimal('33.33')]
```

The shares must always add up to the total exactly. Leftover cents should go to the first people
in the list, one cent each, so $100.00 / 3 should be 33.34, 33.33, 33.33. `Invoice.shares()` has
the same problem.
