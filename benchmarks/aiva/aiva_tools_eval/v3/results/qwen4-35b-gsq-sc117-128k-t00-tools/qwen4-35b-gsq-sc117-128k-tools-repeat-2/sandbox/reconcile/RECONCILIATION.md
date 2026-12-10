# Reconciliation: expenses.csv vs receipts/

## Matches
- Office Supply Co — 2026-11-02 — $45.00 (receipt_office.txt) ✓
- Corner Market — 2026-11-05 — $11.61 (receipt_market.txt) ✓

## Discrepancies
1. **Amount mismatch — CloudHost (2026-11-08):** expenses.csv lists $29.00, but receipt_cloud.txt shows $39.00. Corrected to $39.00 in corrected.csv.
2. **Expense with no receipt — Taxi Fare (2026-11-12, $18.50):** no matching receipt found in receipts/.
3. **Receipt with no expense row — City Parking (2026-11-10, $7.00):** receipt_parking.txt has no corresponding row in expenses.csv.

## Corrections applied
- CloudHost amount changed from 29.00 to 39.00 (per receipt).
