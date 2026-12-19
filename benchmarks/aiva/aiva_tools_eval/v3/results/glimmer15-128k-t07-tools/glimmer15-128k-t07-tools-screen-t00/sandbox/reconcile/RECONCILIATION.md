# Reconciliation

## Matches

- **Office Supply Co — 2026-11-02 — $45.00**: matches `receipts/receipt_office.txt` ($45.00).
- **Corner Market — 2026-11-05 — $11.61**: matches `receipts/receipt_market.txt` ($11.61).

## Discrepancies

- **Amount differs — CloudHost — 2026-11-08**: `expenses.csv` lists $29.00, but `receipts/receipt_cloud.txt` shows $39.00. Corrected to $39.00 in `corrected.csv`.
- **Expense with no receipt — Taxi Fare — 2026-11-12 — $18.50**: no matching receipt in `receipts/`.
- **Receipt with no expense row — City Parking — 2026-11-10 — $7.00**: `receipts/receipt_parking.txt` has no corresponding row in `expenses.csv`.

## Summary

2 of 4 expenses match receipts; 1 amount corrected (CloudHost $29.00 → $39.00), 1 expense has no receipt (Taxi Fare), and 1 receipt has no expense row (City Parking).
