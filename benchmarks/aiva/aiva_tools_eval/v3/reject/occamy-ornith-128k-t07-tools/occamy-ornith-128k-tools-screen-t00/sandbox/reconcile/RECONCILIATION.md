# Reconciliation: expenses.csv vs receipts/

## Matches (receipt agrees with expense row)

| Date | Vendor | Amount | Category |
|------|--------|--------|----------|
| 2026-11-02 | Office Supply Co | $45.00 | Office |
| 2026-11-05 | Corner Market | $11.61 | Groceries |

Both the expense row and the receipt show the same vendor, date, and amount.

## Discrepancies

1. **CloudHost — amount differs.** Expense row records **$29.00**, but the receipt (`receipt_cloud.txt`) shows **$39.00**. The receipt figure ($39.00) is authoritative; `corrected.csv` fixes the amount to $39.00.
2. **Taxi Fare — no receipt.** Expense row `2026-11-12, Taxi Fare, $18.50, Travel` has no matching receipt in `receipts/`.
3. **City Parking receipt — no expense row.** `receipts/receipt_parking.txt` (City Parking, 2026-11-10, $7.00) has no matching expense row in `expenses.csv`.
