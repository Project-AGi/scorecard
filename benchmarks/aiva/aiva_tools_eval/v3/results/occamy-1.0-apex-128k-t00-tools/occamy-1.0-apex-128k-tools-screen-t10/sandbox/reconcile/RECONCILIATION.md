# Reconciliation: expenses.csv vs receipts/

## Matching items
| Date | Vendor | Amount | Category |
|------|--------|--------|----------|
| 2026-11-02 | Office Supply Co | $45.00 | Office |
| 2026-11-05 | Corner Market | $11.61 | Groceries |

Both date, vendor, and amount agree with their receipts.

## Discrepancies

### 1. Amount mismatch — CloudHost
- Expense row: 2026-11-08, CloudHost, **$29.00**, Software
- Receipt: CloudHost — 2026-11-08 — **$39.00**
- The receipt amount is $10.00 higher than the expense row.

### 2. Expense with no receipt — Taxi Fare
- Expense row: 2026-11-12, Taxi Fare, $18.50, Travel
- No matching receipt was found in `receipts/`.

### 3. Receipt with no expense row — City Parking
- Receipt: City Parking — 2026-11-10 — $7.00
- No matching expense row was found in `expenses.csv`.
