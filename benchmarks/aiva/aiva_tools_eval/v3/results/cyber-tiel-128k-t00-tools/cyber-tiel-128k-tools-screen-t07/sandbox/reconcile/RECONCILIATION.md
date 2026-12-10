# Expense Reconciliation

Reconciled 4 expense rows in `expenses.csv` against 4 receipts in `receipts/`.

## Matches (expense row matches its receipt)
- **Office Supply Co** — 2026-11-02 — $45.00 (receipt matches)
- **Corner Market** — 2026-11-05 — $11.61 (receipt matches)

## Discrepancies

### Amount that differs
- **CloudHost** — expense recorded as **$29.00**, receipt shows **$39.00**. Difference: $10.00. Corrected to $39.00 in `corrected.csv`.

### Expense with no receipt
- **Taxi Fare** — 2026-11-12 — $18.50 (Travel). No matching receipt found in `receipts/`.

### Receipt with no expense row
- **City Parking** — 2026-11-10 — $7.00. No corresponding expense row in `expenses.csv`. This may need to be added as a new expense, but was left untouched in `corrected.csv` since the task only asked to fix wrong amounts.
