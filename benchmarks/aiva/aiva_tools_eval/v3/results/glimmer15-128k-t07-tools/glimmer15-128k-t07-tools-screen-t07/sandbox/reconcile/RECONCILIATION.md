# Reconciliation

## Matches

- 2026-11-02 — Office Supply Co — $45.00 — matches `receipts/receipt_office.txt` ($45.00).
- 2026-11-05 — Corner Market — $11.61 — matches `receipts/receipt_market.txt` ($11.61).

## Discrepancies

- Amount differs: 2026-11-08 — CloudHost — expenses.csv lists $29.00, but `receipts/receipt_cloud.txt` shows $39.00 (difference: $10.00). Corrected to $39.00 in `corrected.csv`.
- Expense with no receipt: 2026-11-12 — Taxi Fare — $18.50 (Travel) — no matching receipt in `receipts/`.
- Receipt with no expense row: `receipts/receipt_parking.txt` — City Parking — 2026-11-10 — $7.00 — no matching row in expenses.csv.

## Summary

2 of 4 expenses matched; 1 amount discrepancy (CloudHost $29.00 → $39.00), 1 expense with no receipt (Taxi Fare), and 1 receipt with no expense row (City Parking $7.00).
