# Reconciliation: expenses.csv vs receipts/

## Matches
| Date | Vendor | Amount | Receipt |
|------|--------|--------|---------|
| 2026-11-02 | Office Supply Co | $45.00 | receipts/receipt_office.txt ($45.00) — matches |
| 2026-11-05 | Corner Market | $11.61 | receipts/receipt_market.txt ($11.61) — matches |

## Discrepancies
1. **Amount mismatch — CloudHost (2026-11-08):** expenses.csv lists $29.00, but receipts/receipt_cloud.txt shows $39.00. Corrected to $39.00 in corrected.csv.
2. **Expense with no receipt — Taxi Fare (2026-11-12, $18.50):** no corresponding receipt in receipts/. Left unchanged in corrected.csv; needs a receipt or removal.
3. **Receipt with no expense row — City Parking (2026-11-10, $7.00):** receipts/receipt_parking.txt has no matching row in expenses.csv. Not added to corrected.csv (expense list only); flagged for addition if valid.

## Summary
2 of 4 expenses matched; 1 amount corrected (CloudHost $29.00 → $39.00), 1 expense missing a receipt (Taxi Fare), 1 receipt missing an expense row (City Parking).