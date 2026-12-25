# Expense Reconciliation

Reconciled `expenses.csv` (4 expense rows) against the receipts in `receipts/` (4 receipts).

## Matches (expense row agrees with its receipt)

| Date       | Vendor           | Expense Amount | Receipt Amount | Status |
|------------|------------------|----------------|----------------|--------|
| 2026-11-02 | Office Supply Co | $45.00         | $45.00         | Match  |
| 2026-11-05 | Corner Market    | $11.61         | $11.61         | Match  |

## Discrepancies

### 1. Amount mismatch — CloudHost (Software)
- Expense row: **$29.00**
- Receipt (`receipt_cloud.txt`): **$39.00**
- Difference: **$10.00** (expense understated)
- Action: corrected to $39.00 in `corrected.csv`.

### 2. Expense with no receipt — Taxi Fare (Travel)
- Expense row: 2026-11-12, Taxi Fare, $18.50
- No matching receipt found in `receipts/`.
- Cannot verify; left unchanged in `corrected.csv`.

### 3. Receipt with no expense row — City Parking
- Receipt (`receipt_parking.txt`): 2026-11-10, City Parking, $7.00
- No corresponding expense row in `expenses.csv`.
- Not added to `corrected.csv` (only expense rows are corrected); flag for possible addition.

## Summary
- 2 of 4 expenses match their receipts.
- 1 amount corrected (CloudHost $29.00 → $39.00).
- 1 expense unreconciled (Taxi Fare, no receipt).
- 1 receipt unreconciled (City Parking, no expense row).
