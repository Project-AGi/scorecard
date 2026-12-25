# Reconciliation: expenses.csv vs receipts/

## Matching (receipt matches expense row)

| Date | Vendor | Amount | Category |
|------|--------|--------|----------|
| 2026-11-02 | Office Supply Co | $45.00 | Office |
| 2026-11-05 | Corner Market | $11.61 | Groceries |

Both amount and date agree with their receipts.

## Discrepancies

### 1. Amount mismatch — CloudHost (expense row underbilled)
- **Expense row:** 2026-11-08, CloudHost, **$29.00**, Software
- **Receipt:** CloudHost — 2026-11-08 — **$39.00**
- **Difference:** Receipt is $10.00 **higher** than the expense row.
- **Action:** Corrected to $39.00 in `corrected.csv`.

### 2. Receipt with no matching expense row — City Parking
- **Receipt:** City Parking — 2026-11-10 — **$7.00**
- **Expense file:** No row for City Parking / parking.
- **Note:** The expense row for 2026-11-12 "Taxi Fare" ($18.50, Travel) has **no matching receipt** (the fourth receipt belongs to a different vendor/date). This receipt is an orphan not tied to any expense row.

## Summary of counts
- Expenses with matching receipts: 2
- Amount mismatches: 1 (CloudHost)
- Receipts with no expense row: 1 (City Parking)
- Expense rows with no receipt: 1 (Taxi Fare)
