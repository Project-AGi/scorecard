# Expense Reconciliation

Reconciled `expenses.csv` (4 expenses) against the receipts in `receipts/` (4 receipts).

## Matches (expense row agrees with receipt)

| Date       | Vendor           | Expense | Receipt | Status |
|------------|------------------|---------|---------|--------|
| 2026-11-02 | Office Supply Co | 45.00   | 45.00   | ✓ Match |
| 2026-11-05 | Corner Market    | 11.61   | 11.61   | ✓ Match |

## Discrepancies

### Amounts that differ

- **CloudHost** (2026-11-08, Software): expense recorded as **29.00**, but the receipt shows **39.00**. Difference of 10.00. Corrected to 39.00 in `corrected.csv`.

### Expenses with no receipt

- **Taxi Fare** (2026-11-12, Travel, 18.50): no matching receipt found in `receipts/`.

### Receipts with no expense row

- **City Parking** (2026-11-10, 7.00): a receipt exists but there is no corresponding expense entry in `expenses.csv`.
