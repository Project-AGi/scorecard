# Expense Reconciliation

Reconciled `expenses.csv` (4 expense rows) against the 4 receipts in `receipts/`.

## Matches (expense row agrees with receipt)
| Date | Vendor | Amount | Status |
|------|--------|--------|--------|
| 2026-11-02 | Office Supply Co | $45.00 | Matches receipt |
| 2026-11-05 | Corner Market | $11.61 | Matches receipt |

## Discrepancies

### Amount mismatch (corrected to receipt figure)
| Expense row | Receipt | Expense amount | Receipt amount |
|-------------|---------|----------------|----------------|
| 2026-11-08, CloudHost, Software | receipt_cloud.txt | $29.00 | $39.00 |

The CloudHost expense was recorded as $29.00 but the receipt shows $39.00. Corrected to $39.00 in `corrected.csv`.

### Expense with no receipt
- 2026-11-12, Taxi Fare, $18.50, Travel — no corresponding receipt found.

### Receipt with no expense row
- City Parking, 2026-11-10, $7.00 — no corresponding expense row in `expenses.csv`.

## Summary
- 2 expenses matched their receipts.
- 1 amount discrepancy (CloudHost) corrected to the receipt figure.
- 1 expense (Taxi Fare) has no receipt.
- 1 receipt (City Parking) has no expense row.
