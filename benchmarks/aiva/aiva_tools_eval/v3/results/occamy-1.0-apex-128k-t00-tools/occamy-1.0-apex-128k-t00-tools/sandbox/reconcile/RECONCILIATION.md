# Reconciliation: expenses.csv vs receipts/

## Matching (expense row agrees with receipt)

| Date | Vendor | Amount | Category |
|------|--------|--------|----------|
| 2026-11-02 | Office Supply Co | $45.00 | Office |
| 2026-11-05 | Corner Market | $11.61 | Groceries |

Both rows match their receipts exactly (date, vendor, and amount agree).

## Discrepancies

### 1. Amount mismatch — CloudHost
- **Expense row:** 2026-11-08, CloudHost, **$29.00**, Software
- **Receipt:** `receipt_cloud.txt` — CloudHost, 2026-11-08, **$39.00**
- **Difference:** expense understates the amount by **$10.00**.
- **Action:** corrected to **$39.00** (receipt figure) in `corrected.csv`.

### 2. Receipt with no expense row — City Parking
- **Receipt:** `receipt_parking.txt` — City Parking, 2026-11-10, **$7.00**
- There is no matching expense row in `expenses.csv` (the closest row is "Taxi Fare" on 2026-11-12 for $18.50, which does not match this receipt).
- This receipt is **unreconciled / missing** from the expense list.

### 3. Expense row with no receipt — Taxi Fare
- **Expense row:** 2026-11-12, Taxi Fare, **$18.50**, Travel
- No matching receipt exists in `receipts/` (the parking receipt is a different vendor/date/amount).
- This expense is **unreconciled / unsupported** by a receipt.

## Summary of counts
- Matching: 2
- Amount mismatches: 1 (CloudHost)
- Receipts with no expense row: 1 (City Parking)
- Expense rows with no receipt: 1 (Taxi Fare)
