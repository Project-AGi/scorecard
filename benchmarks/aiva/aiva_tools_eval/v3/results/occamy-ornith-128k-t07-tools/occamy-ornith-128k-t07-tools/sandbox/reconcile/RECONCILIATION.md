# Reconciliation: expenses.csv vs receipts/

## Matches (receipt agrees with expense row)

| Date | Vendor | Amount | Category |
|------|--------|--------|----------|
| 2026-11-02 | Office Supply Co | 45.00 | Office |
| 2026-11-05 | Corner Market | 11.61 | Groceries |

Both the amount and date on these receipts match their expense rows exactly.

## Discrepancies

### 1. Amount differs — CloudHost
- Expense row: 2026-11-08, CloudHost, **29.00**, Software
- Receipt (`receipt_cloud.txt`): CloudHost — 2026-11-08 — **$39.00**
- The receipt shows $39.00, but the expense row records 29.00. The amount is wrong in the expense list and should be **39.00** (reflected in `corrected.csv`).

### 2. Expense with no receipt — Taxi Fare
- Expense row: 2026-11-12, Taxi Fare, 18.50, Travel
- No corresponding receipt exists in `receipts/`.

### 3. Receipt with no expense row — City Parking
- Receipt (`receipt_parking.txt`): City Parking — 2026-11-10 — **$7.00**
- No matching expense row exists in `expenses.csv`.

## Summary of counts
- Expense rows: 4
- Receipts: 4
- Matches: 2
- Amount discrepancies: 1 (CloudHost)
- Expenses without receipts: 1 (Taxi Fare)
- Receipts without expense rows: 1 (City Parking)
