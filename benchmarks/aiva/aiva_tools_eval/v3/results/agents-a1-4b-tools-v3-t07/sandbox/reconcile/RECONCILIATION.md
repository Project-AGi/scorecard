# Expense Reconciliation

## Summary
- Total expenses listed: 4
- Total receipts found: 4
- Matches: 2
- Discrepancies: 2

## Matches
1. **Office Supply Co** — 2026-11-02 — $45.00 (Expense matches receipt)
2. **Corner Market** — 2026-11-05 — $11.61 (Expense matches receipt)

## Discrepancies

### 1. Amount Mismatch
- **CloudHost** — 2026-11-08
  - Expense amount: $29.00
  - Receipt amount: $39.00
  - Difference: $10.00 (expense underreported)

### 2. Receipt with No Expense Row
- **City Parking** — 2026-11-10 — $7.00
  - No corresponding expense entry in expenses.csv

### 3. Expense with No Receipt
- **Taxi Fare** — 2026-11-12 — $18.50
  - No receipt found in receipts folder
