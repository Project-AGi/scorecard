# Expense Reconciliation

## Matches
| Date | Vendor | Amount | Receipt |
|------|--------|--------|---------|
| 2026-11-02 | Office Supply Co | $45.00 | receipts/receipt_office.txt |
| 2026-11-05 | Corner Market | $11.61 | receipts/receipt_market.txt |

## Discrepancies
1. **Amount mismatch — CloudHost (2026-11-08):** expenses.csv lists $29.00, but receipts/receipt_cloud.txt shows **$39.00**. Corrected to $39.00 in corrected.csv.
2. **Expense with no receipt — Taxi Fare (2026-11-12, $18.50):** no corresponding receipt in receipts/.
3. **Receipt with no expense row — City Parking (2026-11-10, $7.00):** receipts/receipt_parking.txt has no matching row in expenses.csv.
