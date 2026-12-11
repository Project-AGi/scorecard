# Expense Reconciliation

Reconciled `expenses.csv` against the four receipts in `receipts/`.

## Matches
| Date | Vendor | Amount | Receipt | Status |
|------|--------|--------|---------|--------|
| 2026-11-02 | Office Supply Co | 45.00 | receipt_office.txt | ✓ Amount matches |
| 2026-11-05 | Corner Market | 11.61 | receipt_market.txt | ✓ Amount matches |

## Discrepancies

### 1. CloudHost — amount differs
- Expense row: 2026-11-08, **29.00**
- Receipt (`receipt_cloud.txt`): 2026-11-08, **39.00**
- Difference: **10.00** — the expense understates the receipt.
- Action: corrected to 39.00 in `corrected.csv`.

### 2. Taxi Fare — expense with no receipt
- Expense row: 2026-11-12, Taxi Fare, 18.50 (Travel)
- No matching receipt in `receipts/`.

### 3. City Parking — receipt with no expense row
- Receipt (`receipt_parking.txt`): 2026-11-10, City Parking, 7.00
- No matching expense row in `expenses.csv`.

## Summary
2 of 4 expense rows match their receipts. The CloudHost amount was fixed (29.00 → 39.00). One expense (Taxi Fare, 18.50) has no receipt, and one receipt (City Parking, 7.00) has no expense row.
