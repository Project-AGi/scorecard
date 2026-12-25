# Reconciliation: expenses.csv vs receipts/

## Matching items

| Date | Vendor | Amount | Category | Status |
|------|--------|--------|----------|--------|
| 2026-11-02 | Office Supply Co | $45.00 | Office | Receipt matches (receipt_office.txt) |
| 2026-11-05 | Corner Market | $11.61 | Groceries | Receipt matches (receipt_market.txt) |

## Discrepancies

### 1. Amount mismatch — CloudHost
- **Expense row:** 2026-11-08, CloudHost, $29.00, Software
- **Receipt:** receipt_cloud.txt shows CloudHost — 2026-11-08 — $39.00
- **Difference:** Receipt is $10.00 higher than the expense row.
- **Resolution:** Corrected amount in corrected.csv = $39.00.

### 2. Receipt with no expense row — City Parking
- **Receipt:** receipt_parking.txt shows City Parking — 2026-11-10 — $7.00
- **Expense row:** None. There is no matching vendor/date in expenses.csv.
- **Note:** This is distinct from the "Taxi Fare" travel expense (2026-11-12, $18.50), which has a different vendor, date, and amount.

### 3. Expense with no receipt — Taxi Fare
- **Expense row:** 2026-11-12, Taxi Fare, $18.50, Travel
- **Receipt:** No matching receipt exists in receipts/.
- (The remaining receipt, receipt_parking.txt, belongs to City Parking, not to this taxi fare.)
