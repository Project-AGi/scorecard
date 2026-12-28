# Reconciliation

## Matches
- **Office Supply Co — 2026-11-02:** expense and receipt both show **$45.00**.
- **Corner Market — 2026-11-05:** expense and receipt both show **$11.61**.

## Discrepancies
- **Amount mismatch — CloudHost — 2026-11-08:** the expense row shows **$29.00**, but the receipt shows **$39.00**. The amount was corrected to **$39.00** in `corrected.csv`.
- **Expense with no receipt:** **Taxi Fare — 2026-11-12 — $18.50**.
- **Receipt with no expense row:** **City Parking — 2026-11-10 — $7.00**.

`corrected.csv` retains the four original expense rows and updates only the incorrect CloudHost amount; the unmatched parking receipt was not added as an expense.
