# Reconciliation: expenses.csv vs receipts/

Expenses to reconcile: 4. Receipts available: 4. Expenses with no receipt: 1. Receipts with no expense row: 1. Amount mismatches: 1.

## Matches
- 2026-11-02 Office Supply Co $45.00: expenses.csv amount 45.00 matches receipt_cloud.txt $45.00. MATCH.
- 2026-11-05 Corner Market $11.61: expenses.csv amount 11.61 matches receipt_market.txt $11.61. MATCH.

## Discrepancies
1. 2026-11-08 CloudHost $29.00 vs receipt_cloud.txt $39.00. Amount differs: expenses.csv says 29.00, receipts say 39.00. Corrected amount: 39.00.
2. 2026-11-12 Taxi Fare $18.50: no receipt found in receipts/. There is no receipt to compare against. Corrected amount: 18.50 (unchanged).
3. receipt_parking.txt ($7.00 City Parking 2026-11-10) has no matching expense row in expenses.csv. There is no expense to apply this to. Corrected amount: N/A.
