# Reconciliation: expenses.csv vs receipts/

Four expense rows were reconciled against the four receipts in `receipts/`.

## Matches

| Date | Vendor | Amount | Category | Receipt |
|------|--------|--------|----------|---------|
| 2026-11-02 | Office Supply Co | $45.00 | Office | `receipt_office.txt` — $45.00 ✓ |
| 2026-11-05 | Corner Market | $11.61 | Groceries | `receipt_market.txt` — $11.61 ✓ |

Both date, vendor, and amount agree for these two rows.

## Discrepancies

1. **CloudHost — amount differs.** `expenses.csv` records $29.00 (2026-11-08, Software), but `receipt_cloud.txt` shows **$39.00**. The receipt figure is treated as authoritative.
2. **Taxi Fare — no receipt.** The expense row for 2026-11-12 ($18.50, Travel) has no matching receipt in `receipts/`.
3. **City Parking receipt — no expense row.** `receipt_parking.txt` (City Parking, 2026-11-10, $7.00) has no corresponding entry in `expenses.csv`.

## Summary

- Matched: 2 of 4 expenses
- Discrepancies: 3 (1 amount mismatch, 1 expense with no receipt, 1 receipt with no expense)
