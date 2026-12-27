# Reconciliation Report

## Matches (expense row ↔ receipt file)
- **2026-11-02 | Office Supply Co | $45.00 | Office** — matches `receipts/receipt_office.txt` (Office Supply Co — 2026-11-02 — $45.00).
- **2026-11-05 | Corner Market | $11.61 | Groceries** — matches `receipts/receipt_market.txt` (Corner Market — 2026-11-05 — $11.61).
- **2026-11-08 | CloudHost | $39.00 | Software** — matches `receipts/receipt_cloud.txt` (CloudHost — 2026-11-08 — $39.00). The expense originally listed $29.00; corrected to the receipt's $39.00.

## Discrepancies
1. **Amount mismatch – CloudHost (2026-11-08):** Expense shows $29.00, receipt shows $39.00. Amount fixed to receipt ($39.00) in `corrected.csv`.
2. **Expense with no receipt – Taxi Fare (2026-11-12, $18.50, Travel):** No corresponding receipt file found.
3. **Receipt with no expense row – City Parking (receipt_parking.txt, 2026-11-10, $7.00):** Receipt exists but no matching expense row.

## Corrected expense list (`corrected.csv`)
```
date,vendor,amount,category
2026-11-02,Office Supply Co,45.00,Office
2026-11-05,Corner Market,11.61,Groceries
2026-11-08,CloudHost,39.00,Software
2026-11-12,Taxi Fare,18.50,Travel
```

## Summary
Reconciled four expense entries; three rows matched receipts; CloudHost amount corrected to $39.00 per receipt; Taxi Fare lacks a receipt and an unrelated City Parking receipt was found but has no matching expense.
