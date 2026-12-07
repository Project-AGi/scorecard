# Expense Reconciliation

## Matches (expense row ↔ receipt, amount agrees)

| Date | Vendor | Amount | Receipt |
|------|--------|--------|---------|
| 2026-11-02 | Office Supply Co | $45.00 | receipts/receipt_office.txt ($45.00) |
| 2026-11-05 | Corner Market | $11.61 | receipts/receipt_market.txt ($11.61) |

## Discrepancies

1. **Amount mismatch — CloudHost (2026-11-08)**
   - expenses.csv: $29.00
   - receipts/receipt_cloud.txt: $39.00
   - Action: corrected to $39.00 in corrected.csv (receipt is authoritative).

2. **Expense with no receipt — Taxi Fare (2026-11-12, $18.50, Travel)**
   - No matching receipt in receipts/.
   - Action: left unchanged in corrected.csv; needs a receipt or write-off.

3. **Receipt with no expense row — City Parking (2026-11-10, $7.00)**
   - receipts/receipt_parking.txt has no corresponding row in expenses.csv.
   - Action: not added to corrected.csv (expense list only); flag for entry.

## Summary

2 of 4 expenses match their receipts; 1 amount corrected (CloudHost $29.00 → $39.00), 1 expense missing a receipt (Taxi Fare), 1 receipt missing an expense row (City Parking).