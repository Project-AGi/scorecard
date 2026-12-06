# Reconciliation: expenses.csv vs receipts/

## Matching (receipt confirmed)

| Date | Vendor | Amount | Category |
|------|--------|--------|----------|
| 2026-11-02 | Office Supply Co | 45.00 | Office |
| 2026-11-05 | Corner Market | 11.61 | Groceries |

Both the expense row and the corresponding receipt agree on date, vendor, and amount.

## Discrepancies

1. **Amount mismatch — CloudHost**
   - Expense row: 2026-11-08, CloudHost, **29.00**, Software
   - Receipt (`receipt_cloud.txt`): CloudHost, 2026-11-08, **$39.00**
   - The receipt amount is $10.00 higher than the expense row.

2. **Receipt with no expense row — City Parking**
   - Receipt (`receipt_parking.txt`): City Parking, 2026-11-10, **$7.00**
   - No matching entry exists in `expenses.csv` (the 2026-11-12 Taxi Fare of 18.50 is a different vendor/date/amount and is not this receipt).

## Summary of unmatched items

- Expenses with no receipt: none.
- Receipts with no expense row: City Parking ($7.00, 2026-11-10).
