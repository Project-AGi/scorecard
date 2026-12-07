# Expense Reconciliation

Reconciled `expenses.csv` (4 rows) against the receipts in `receipts/` (4 files).

## Matches (expense row agrees with receipt)
| Date | Vendor | Amount | Status |
|------|--------|--------|--------|
| 2026-11-02 | Office Supply Co | $45.00 | Matches receipt (`receipt_office.txt`) |
| 2026-11-05 | Corner Market | $11.61 | Matches receipt (`receipt_market.txt`) |

## Discrepancies

### Amount mismatch
- **CloudHost (2026-11-08, Software)** — expense row records **$29.00**, but the receipt (`receipt_cloud.txt`) shows **$39.00**. Difference of **$10.00**. Corrected to $39.00 in `corrected.csv`.

### Expense with no receipt
- **Taxi Fare (2026-11-12, Travel, $18.50)** — no receipt found in `receipts/`. Cannot verify.

### Receipt with no expense row
- **City Parking (2026-11-10, $7.00)** — present in `receipt_parking.txt` but there is no corresponding expense row. May need to be added.

## Summary
2 of 4 expenses match their receipts; 1 has an amount mismatch (CloudHost), 1 expense has no receipt (Taxi Fare), and 1 receipt has no expense row (City Parking).
