# Reconciliation: expenses.csv vs receipts/

## Matching (receipt confirmed)

| Date | Vendor | Amount | Category |
|------|--------|--------|----------|
| 2026-11-02 | Office Supply Co | 45.00 | Office |
| 2026-11-05 | Corner Market | 11.61 | Groceries |

Both amounts match their receipts exactly.

## Discrepancies

### 1. Amount mismatch — CloudHost
- **Expense row:** 2026-11-08, CloudHost, **29.00**, Software
- **Receipt:** receipt_cloud.txt — CloudHost — 2026-11-08 — **$39.00**
- **Difference:** receipt is $10.00 higher than the expense row.

### 2. Expense with no receipt — Taxi Fare
- **Expense row:** 2026-11-12, Taxi Fare, 18.50, Travel
- **Receipt:** none found. (The fourth receipt, `receipt_parking.txt`, belongs to a different vendor/date and does not correspond to this row.)

### 3. Receipt with no expense row — City Parking
- **Receipt:** receipt_parking.txt — City Parking — 2026-11-10 — **$7.00**
- **Expense row:** none found.
