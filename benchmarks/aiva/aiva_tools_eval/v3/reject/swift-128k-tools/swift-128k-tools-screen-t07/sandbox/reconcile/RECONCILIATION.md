# Expense Reconciliation

Source: `expenses.csv` vs `receipts/`

## Matches (no issues)

| Date | Vendor | Amount |
|------|--------|--------|
| 2026-11-02 | Office Supply Co | $45.00 |
| 2026-11-05 | Corner Market | $11.61 |

## Discrepancies

### 1. Amount mismatch: CloudHost
- `expenses.csv` (2026-11-08): **$29.00**
- `receipts/receipt_cloud.txt` (2026-11-08): **$39.00**
- Difference: $10.00. The expense row is corrected to $39.00 in `corrected.csv`.

### 2. Expense with no receipt: Taxi Fare
- `expenses.csv` (2026-11-12): Taxi Fare, $18.50 (Travel)
- No corresponding receipt found in `receipts/`.

### 3. Receipt with no expense row: City Parking
- `receipts/receipt_parking.txt`: City Parking, 2026-11-10, $7.00
- No corresponding expense row in `expenses.csv`.

## Summary
2 of 4 expense rows match their receipts exactly. 1 amount was corrected (CloudHost $29.00 → $39.00), 1 expense has no receipt (Taxi Fare $18.50), and 1 receipt has no expense row (City Parking $7.00).
