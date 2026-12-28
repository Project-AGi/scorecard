# Reconciliation: expenses.csv vs receipts/

## Matches
- **Office Supply Co** — 2026-11-02 — $45.00 (expense and receipt agree)
- **Corner Market** — 2026-11-05 — $11.61 (expense and receipt agree)

## Discrepancies
1. **Amount mismatch — CloudHost (2026-11-08):** expenses.csv lists $29.00, but the receipt shows $39.00. Corrected to $39.00 in corrected.csv.
2. **Expense with no receipt — Taxi Fare (2026-11-12, $18.50):** no receipt exists in receipts/ for this expense.
3. **Receipt with no expense row — City Parking (2026-11-10, $7.00):** receipts/receipt_parking.txt has no corresponding row in expenses.csv.

## Notes
- corrected.csv fixes the CloudHost amount to the receipt's figure ($39.00). The Taxi Fare row is left unchanged because there is no receipt to verify it against; the City Parking receipt has no expense row to update.
