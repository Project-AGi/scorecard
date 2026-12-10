# Expense Reconciliation

## Matches (CSV row ↔ receipt)
| Date | Vendor | Amount (CSV) | Amount (Receipt) | Status |
|------|--------|--------------|------------------|--------|
| 2026-11-02 | Office Supply Co | 45.00 | 45.00 | ✅ Match |
| 2026-11-05 | Corner Market | 11.61 | 11.61 | ✅ Match |

## Discrepancies

### 1. Amount mismatch — CloudHost (2026-11-08)
- CSV amount: **29.00**
- Receipt amount (`receipts/receipt_cloud.txt`): **39.00**
- Action: corrected the CSV amount to 39.00 (receipt taken as authoritative).

### 2. Expense with no receipt — Taxi Fare (2026-11-12, 18.50)
- No corresponding receipt found in `receipts/`.
- Action: left unchanged in `corrected.csv`; flagged for a missing receipt.

### 3. Receipt with no expense row — City Parking (2026-11-10, 7.00)
- `receipts/receipt_parking.txt` has no matching row in `expenses.csv`.
- Action: not added to `corrected.csv`; flagged for review (add expense row if valid).

## Summary
Of 4 expenses: 2 matched exactly, 1 amount corrected (CloudHost 29.00 → 39.00), 1 missing a receipt (Taxi Fare), and 1 receipt had no expense row (City Parking).