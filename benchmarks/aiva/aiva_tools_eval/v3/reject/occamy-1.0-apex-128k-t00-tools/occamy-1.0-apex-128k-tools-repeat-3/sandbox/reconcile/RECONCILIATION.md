# Reconciliation: expenses.csv vs receipts/

## Matching (receipt confirmed)

| Date | Vendor | Amount | Category | Status |
|------|--------|--------|----------|--------|
| 2026-11-02 | Office Supply Co | 45.00 | Office | Receipt matches ($45.00) |
| 2026-11-05 | Corner Market | 11.61 | Groceries | Receipt matches ($11.61) |

## Discrepancies

### 1. Amount mismatch — CloudHost
- **Expense row:** 2026-11-08, CloudHost, **29.00**, Software
- **Receipt:** receipt_cloud.txt — CloudHost — 2026-11-08 — **$39.00**
- **Difference:** expense underreported by 10.00 (receipt is higher).

### 2. Receipt with no expense row — City Parking
- **Receipt:** receipt_parking.txt — City Parking — 2026-11-10 — **$7.00**
- No matching expense entry exists in expenses.csv.

### 3. Expense with no receipt — Taxi Fare
- **Expense row:** 2026-11-12, Taxi Fare, **18.50**, Travel
- No corresponding receipt found in receipts/.
