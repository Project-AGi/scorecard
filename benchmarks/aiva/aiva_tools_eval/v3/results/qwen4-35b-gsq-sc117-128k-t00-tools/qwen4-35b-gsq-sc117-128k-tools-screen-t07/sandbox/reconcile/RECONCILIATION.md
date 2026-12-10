# Reconciliation: expenses.csv vs receipts/

## Matches
- Office Supply Co, 2026-11-02 — CSV $45.00, receipt (receipt_office.txt) $45.00 ✓
- Corner Market, 2026-11-05 — CSV $11.61, receipt (receipt_market.txt) $11.61 ✓

## Discrepancies

### Amount differs
- CloudHost, 2026-11-08 — CSV says $29.00, receipt (receipt_cloud.txt) says $39.00.
  Corrected to $39.00 in corrected.csv.

### Expense with no receipt
- Taxi Fare, 2026-11-12, $18.50 (Travel) — no matching receipt in receipts/. Left unchanged.

### Receipt with no expense row
- City Parking, 2026-11-10, $7.00 (receipt_parking.txt) — no corresponding row in expenses.csv. Not added to corrected.csv (kept as-is; flagged for review).