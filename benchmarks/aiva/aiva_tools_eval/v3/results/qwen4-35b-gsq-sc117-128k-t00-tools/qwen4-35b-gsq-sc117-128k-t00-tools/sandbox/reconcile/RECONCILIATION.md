# Expense Reconciliation

Reconciled `expenses.csv` (4 rows) against the receipts in `receipts/` (4 files).

## Matches (expense row agrees with receipt)

| Date       | Vendor           | Amount   | Category  | Status |
|------------|------------------|----------|-----------|--------|
| 2026-11-02 | Office Supply Co | $45.00   | Office    | Matches receipt |
| 2026-11-05 | Corner Market    | $11.61   | Groceries | Matches receipt |

## Discrepancies

### Amounts that differ

- **CloudHost** (2026-11-08, Software): expense row says **$29.00**, but the receipt (`receipt_cloud.txt`) shows **$39.00**. Difference of $10.00. Corrected to $39.00 in `corrected.csv`.

### Expenses with no receipt

- **Taxi Fare** (2026-11-12, Travel, $18.50): no corresponding receipt found in `receipts/`.

### Receipts with no expense row

- **City Parking** (2026-11-10, $7.00, `receipt_parking.txt`): no matching expense row in `expenses.csv`.

## Summary

- 2 expenses match their receipts.
- 1 amount discrepancy (CloudHost: $29.00 → $39.00).
- 1 expense with no receipt (Taxi Fare).
- 1 receipt with no expense row (City Parking).
