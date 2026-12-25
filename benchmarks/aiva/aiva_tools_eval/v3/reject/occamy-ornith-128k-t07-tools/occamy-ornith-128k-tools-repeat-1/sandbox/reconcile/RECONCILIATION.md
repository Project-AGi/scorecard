# Reconciliation: expenses.csv vs receipts/

## Matches (no discrepancy)

| Date | Vendor | Expense amount | Receipt amount | Status |
|------|--------|----------------|-----------------|--------|
| 2026-11-02 | Office Supply Co | $45.00 | $45.00 | ✓ Matched |
| 2026-11-05 | Corner Market | $11.61 | $11.61 | ✓ Matched |

## Discrepancies

### 1. Amount mismatch — CloudHost
- Expense row: 2026-11-08, CloudHost, **$29.00** (Software)
- Receipt: `receipt_cloud.txt`, CloudHost — 2026-11-08 — **$39.00**
- The receipt figure ($39.00) is authoritative. The expense amount is corrected to $39.00 in `corrected.csv`.

### 2. Expense with no receipt — Taxi Fare
- Expense row: 2026-11-12, Taxi Fare, **$18.50** (Travel)
- No matching receipt exists in `receipts/`.

### 3. Receipt with no expense row — City Parking
- Receipt: `receipt_parking.txt`, City Parking — 2026-11-10 — **$7.00**
- No matching expense row exists in `expenses.csv`.
