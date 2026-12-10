# Reconciliation: expenses.csv vs receipts/

## Matching (no issues)

| Date | Vendor | Category | Expense amount | Receipt amount | Status |
|------|--------|----------|----------------|----------------|--------|
| 2026-11-02 | Office Supply Co | Office | $45.00 | $45.00 | Match ✓ |
| 2026-11-05 | Corner Market | Groceries | $11.61 | $11.61 | Match ✓ |

## Discrepancies

1. **Amount mismatch — CloudHost**
   - Expense row: 2026-11-08, CloudHost, $29.00 (Software)
   - Receipt: CloudHost — 2026-11-08 — $39.00
   - The receipt shows **$39.00**, but the expense was recorded as **$29.00** (a $10.00 difference).
   - Corrected to the receipt figure: **$39.00** (see corrected.csv).

2. **Expense with no receipt — Taxi Fare**
   - 2026-11-12, Taxi Fare, $18.50, Travel
   - No matching receipt found in `receipts/`.

3. **Receipt with no expense row — City Parking**
   - City Parking — 2026-11-10 — $7.00
   - No matching expense row found in `expenses.csv`.

## Summary of counts

- Expense rows: 4
- Receipts: 4
- Matches: 2
- Amount discrepancies: 1 (CloudHost)
- Expenses with no receipt: 1 (Taxi Fare)
- Receipts with no expense: 1 (City Parking)
