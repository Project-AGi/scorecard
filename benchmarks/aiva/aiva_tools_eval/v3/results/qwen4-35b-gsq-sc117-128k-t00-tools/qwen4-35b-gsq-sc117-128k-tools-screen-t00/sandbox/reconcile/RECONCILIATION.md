# Reconciliation: expenses.csv vs receipts/

## Matches
- 2026-11-02 — Office Supply Co — $45.00 (receipt_office.txt) ✓
- 2026-11-05 — Corner Market — $11.61 (receipt_market.txt) ✓

## Discrepancies
1. **Amount mismatch — CloudHost (2026-11-08):** expenses.csv lists $29.00; receipt_cloud.txt shows $39.00. Corrected to $39.00 in corrected.csv.
2. **Expense with no receipt — Taxi Fare (2026-11-12, $18.50):** no matching receipt in receipts/. Left unchanged in corrected.csv; needs a receipt or removal.
3. **Receipt with no expense row — City Parking (2026-11-10, $7.00):** receipt_parking.txt has no corresponding row in expenses.csv. Not added to corrected.csv; needs review.

## Result
corrected.csv contains the original four expense rows with the CloudHost amount fixed from $29.00 to $39.00.
