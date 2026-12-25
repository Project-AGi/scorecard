# Reconciliation: expenses.csv vs receipts/

## Matching (amounts agree)

| Date | Vendor | Amount | Category | Receipt |
|------|--------|--------|----------|---------|
| 2026-11-02 | Office Supply Co | 45.00 | Office | receipt_office.txt ($45.00) |
| 2026-11-05 | Corner Market | 11.61 | Groceries | receipt_market.txt ($11.61) |

## Discrepancies

### 1. Amount mismatch — CloudHost
- **Expense row:** 2026-11-08, CloudHost, **29.00**, Software
- **Receipt:** receipt_cloud.txt — CloudHost, 2026-11-08, **$39.00**
- **Difference:** expense understated by 10.00 (receipt is higher).

### 2. Expense with no receipt — Taxi Fare
- **Expense row:** 2026-11-12, Taxi Fare, 18.50, Travel
- **Receipt:** none found in receipts/.

### 3. Receipt with no expense row — City Parking
- **Receipt:** receipt_parking.txt — City Parking, 2026-11-10, $7.00
- **Expense row:** none found in expenses.csv.

## Summary counts
- Matching: 2
- Amount mismatches: 1
- Expenses without receipts: 1
- Receipts without expenses: 1