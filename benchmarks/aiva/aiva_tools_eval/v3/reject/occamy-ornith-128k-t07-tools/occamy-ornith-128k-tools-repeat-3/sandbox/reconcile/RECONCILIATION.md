# Reconciliation: expenses.csv vs receipts/

Four expense rows were matched against the four receipts in `receipts/`.

## Matches

| Date | Vendor | Amount | Category | Receipt |
|------|--------|--------|----------|---------|
| 2026-11-02 | Office Supply Co | $45.00 | Office | `receipt_office.txt` — $45.00 ✓ |
| 2026-11-05 | Corner Market | $11.61 | Groceries | `receipt_market.txt` — $11.61 ✓ |

Both date, vendor, and amount agree on these two rows.

## Discrepancies

1. **CloudHost — amount mismatch.** Expense row lists **$29.00**, but `receipt_cloud.txt` shows **$39.00** (date and vendor agree). The amount is wrong in the expense list; corrected to **$39.00**.
2. **Taxi Fare — no matching receipt.** The expense row `2026-11-12, Taxi Fare, $18.50, Travel` has no corresponding receipt.
3. **City Parking receipt — no expense row.** `receipt_parking.txt` (City Parking, 2026-11-10, $7.00) does not correspond to any expense row (the closest row, Taxi Fare, differs in vendor, date, and amount).

## Summary

- 2 of 4 expenses reconciled cleanly.
- 1 amount corrected ($29.00 → $39.00).
- 1 expense row with no receipt (Taxi Fare).
- 1 receipt with no expense row (City Parking).