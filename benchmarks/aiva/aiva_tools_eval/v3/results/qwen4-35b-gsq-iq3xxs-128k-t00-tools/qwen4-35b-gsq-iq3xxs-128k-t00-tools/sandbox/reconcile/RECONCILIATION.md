# Reconciliation: expenses.csv vs receipts/

## Matches
- 2026-11-02 — Office Supply Co — $45.00 (receipt_office.txt) ✓
- 2026-11-05 — Corner Market — $11.61 (receipt_market.txt) ✓

## Discrepancies
1. **Amount mismatch:** 2026-11-08 — CloudHost — CSV says $29.00, receipt (receipt_cloud.txt) says $39.00. Corrected to $39.00.
2. **Expense with no receipt:** 2026-11-12 — Taxi Fare — $18.50 (Travel). No matching receipt in receipts/.
3. **Receipt with no expense row:** 2026-11-10 — City Parking — $7.00 (receipt_parking.txt). Not present in expenses.csv.

## Corrections applied in corrected.csv
- CloudHost amount changed from 29.00 to 39.00.
- Taxi Fare and City Parking left as-is (no receipt to correct against; parking receipt noted here only).