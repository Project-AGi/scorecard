# Reconciliation: expenses.csv vs receipts/

## Matches (amount agrees with receipt)
- 2026-11-02 — Office Supply Co — $45.00 — matches receipt_office.txt ($45.00)
- 2026-11-05 — Corner Market — $11.61 — matches receipt_market.txt ($11.61)

## Discrepancies

### Amount differs
- 2026-11-08 — CloudHost — CSV says $29.00, receipt_cloud.txt says $39.00.
  Corrected to $39.00 in corrected.csv.

### Expense with no receipt
- 2026-11-12 — Taxi Fare — $18.50 (Travel) — no matching receipt in receipts/.

### Receipt with no expense row
- receipt_parking.txt — City Parking — 2026-11-10 — $7.00 — not present in expenses.csv.

## Action taken
- corrected.csv: CloudHost amount changed from 29.00 to 39.00. All other rows unchanged.
- Unresolved items needing human follow-up: missing receipt for Taxi Fare; City Parking receipt has no expense row (add it or explain it).
