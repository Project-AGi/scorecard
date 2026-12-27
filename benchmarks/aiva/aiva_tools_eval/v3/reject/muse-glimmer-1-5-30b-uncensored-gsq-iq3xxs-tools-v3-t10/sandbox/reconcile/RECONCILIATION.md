# Reconciliation

Compared `expenses.csv` (4 expenses) against the receipts in `receipts/` (4 receipts).

## Matches

- **Office Supply Co** — 2026-11-02 — $45.00: matches `receipts/receipt_office.txt` ($45.00).
- **Corner Market** — 2026-11-05 — $11.61: matches `receipts/receipt_market.txt` ($11.61).

## Discrepancies

### Amount differs

- **CloudHost** — 2026-11-08: expense lists $29.00, but `receipts/receipt_cloud.txt` shows $39.00 (difference: $10.00). Corrected to $39.00 in `corrected.csv`.

### Expense with no receipt

- **Taxi Fare** — 2026-11-12 — $18.50 (Travel): no receipt in `receipts/` for this expense.

### Receipt with no expense row

- **City Parking** — 2026-11-10 — $7.00 (`receipts/receipt_parking.txt`): no corresponding row in `expenses.csv`.

## Summary

2 of 4 expenses match their receipts exactly; 1 amount was wrong (CloudHost), 1 expense (Taxi Fare) has no receipt, and 1 receipt (City Parking) has no expense row.
