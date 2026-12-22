# Reconciliation: expenses.csv vs receipts/

## Matches
- **Office Supply Co — 2026-11-02 — $45.00** (receipt_office.txt): matches expense row exactly.
- **Corner Market — 2026-11-05 — $11.61** (receipt_market.txt): matches expense row exactly.

## Discrepancies
- **CloudHost — 2026-11-08**: expense row says **$29.00** but the receipt (receipt_cloud.txt) says **$39.00**. Amount differs; the receipt figure is treated as correct.
- **Taxi Fare — 2026-11-12 — $18.50**: expense row exists with **no matching receipt**.
- **City Parking — 2026-11-10 — $7.00** (receipt_parking.txt): receipt exists with **no matching expense row**.
