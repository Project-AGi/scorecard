# Expense Reconciliation

Reconciled `expenses.csv` (4 rows) against the receipts in `receipts/` (4 files).

## Matches
| Date | Vendor | Expense | Receipt | Status |
|------|--------|---------|---------|--------|
| 2026-11-02 | Office Supply Co | $45.00 | $45.00 | Match |
| 2026-11-05 | Corner Market | $11.61 | $11.61 | Match |

## Discrepancies
1. **Amount mismatch — CloudHost (2026-11-08, Software):** expense recorded as $29.00, but the receipt shows $39.00. Difference of $10.00. Corrected to $39.00 in `corrected.csv`.
2. **Expense with no receipt — Taxi Fare (2026-11-12, Travel):** $18.50 recorded, but no matching receipt found in `receipts/`.
3. **Receipt with no expense row — City Parking (2026-11-10):** receipt for $7.00 exists, but there is no corresponding expense entry in `expenses.csv`.

## Summary
- 2 of 4 expenses match their receipts exactly.
- 1 amount corrected (CloudHost: $29.00 → $39.00).
- 1 expense lacks a receipt (Taxi Fare).
- 1 receipt has no expense row (City Parking).
