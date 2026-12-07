# Expense Reconciliation

Reconciled `expenses.csv` (4 expense rows) against the receipts in `receipts/` (4 receipts).

## Matches (expense row agrees with its receipt)

| Date       | Vendor           | Expense | Receipt | Status |
|------------|------------------|---------|---------|--------|
| 2026-11-02 | Office Supply Co | $45.00  | $45.00  | ✓ Match |
| 2026-11-05 | Corner Market    | $11.61  | $11.61  | ✓ Match |

## Discrepancies

### 1. Amount mismatch — CloudHost
- Expense row: 2026-11-08, CloudHost, **$29.00**, Software
- Receipt (`receipt_cloud.txt`): CloudHost, 2026-11-08, **$39.00**
- Date and vendor agree, but the amount differs by $10.00. Receipt figure is authoritative → corrected to $39.00.

### 2. Expense with no receipt — Taxi Fare
- Expense row: 2026-11-12, Taxi Fare, $18.50, Travel
- No corresponding receipt found in `receipts/`.

### 3. Receipt with no expense row — City Parking
- Receipt (`receipt_parking.txt`): City Parking, 2026-11-10, **$7.00**
- No corresponding expense row in `expenses.csv`. This charge is not recorded in the expense list.

## Summary of corrections
- CloudHost amount corrected from $29.00 to $39.00 (see `corrected.csv`).
- Office Supply Co and Corner Market left unchanged (already correct).
- Taxi Fare and the City Parking receipt are flagged above but not added, as they are out of scope for an amount-only correction.
