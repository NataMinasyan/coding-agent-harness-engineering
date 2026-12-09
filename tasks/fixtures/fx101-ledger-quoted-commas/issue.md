Importing a bank export fails when a description contains a comma

My bank's CSV export puts quotes around descriptions that contain commas. Loading it fails:

```python
>>> from ledger import parse_ledger
>>> parse_ledger('date,description,category,amount\n2026-01-03,"Lunch, team",food,42.50\n')
ledger.parser.LedgerError: line 2: expected 4 fields, got 5
```

Spreadsheet programs open the same file fine. Descriptions with quotes inside (written as `""`) are
also in the export. Rows with the wrong number of fields should still be reported as errors.
