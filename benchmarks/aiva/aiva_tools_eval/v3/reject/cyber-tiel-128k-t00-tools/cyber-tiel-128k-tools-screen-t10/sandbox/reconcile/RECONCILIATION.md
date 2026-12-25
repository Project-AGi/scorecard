# Reconciliation: expenses.csv vs receipts/

Four expenses were recorded in `expenses.csv` and four receipts are held in `receipts/`.

## Matches (expense row matches a receipt)

| Date | Vendor | Expense amount | Receipt amount | Status |
|------|--------|---------------:|---------------:|--------|
| 2026-11-02 | Office Supply Co | 45.00 | 45.00 | OK |
| 2026-11-05 | Corner Market | 11.61 | 11.61 | OK |

Both the amount and vendor/date agree, so these two rows are correct as recorded.

## Discrepancies

### 1. Amount differs — CloudHost
- Expense row: **29.00** under "Software".
- Receipt (`receipts/receipt_cloud.txt`): **39.00**.
- The expense is under-stated by **10.00**. This value was corrected in `corrected.csv` to the receipt's figure of 39.00.

### 2. Expense with no receipt — Taxi Fare
- Row: 2026-11-12, Taxi Fare, 18.50, Travel.
- No matching receipt exists in `receipts/`. Kept at the original recorded amount (18.50) in the corrected file.

### 3. Receipt with no expense row — City Parking
- Receipt (`receipts/receipt_parking.txt`): City Parking, 2026-11-10, **7.00**.
- There is no corresponding expense row, so this charge was never recorded. It is not added to `corrected.csv` (which only adjusts recorded expenses), but it should be entered as a new expense.

## Summary
2 of 4 expenses reconcile cleanly. 1 has a wrong amount (CloudHost: 29.00 → 39.00). 1 expense has no receipt (Taxi Fare: 18.50). 1 receipt has no expense row (City Parking: 7.00).
