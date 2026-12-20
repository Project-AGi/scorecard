# Reconciliation

Reconciled `expenses.csv` (4 expense rows) against the receipts in `receipts/` (4 receipts).

## Matches

- **Office Supply Co — 2026-11-02 — $45.00** — Matches `receipts/receipt_office.txt` (Office Supply Co, 2026-11-02, $45.00).
- **Corner Market — 2026-11-05 — $11.61** — Matches `receipts/receipt_market.txt` (Corner Market, 2026-11-05, $11.61).

## Discrepancies

### Amount differs

- **CloudHost — 2026-11-08** — `expenses.csv` lists **$29.00**, but `receipts/receipt_cloud.txt` shows **$39.00**. Difference: $10.00 (receipt is $10.00 higher). Corrected in `corrected.csv` to $39.00.

### Expense with no receipt

- **Taxi Fare — 2026-11-12 — $18.50 (Travel)** — No receipt in `receipts/` for Taxi Fare on 2026-11-12 (or for any taxi expense). Unreconciled.

### Receipt with no expense row

- **City Parking — 2026-11-10 — $7.00** — `receipts/receipt_parking.txt` shows City Parking, 2026-11-10, $7.00, but there is no corresponding row in `expenses.csv`.

## Summary

Summary: 2 matches, 1 amount discrepancy (CloudHost), 1 expense with no receipt (Taxi Fare), and 1 receipt with no expense row (City Parking).
