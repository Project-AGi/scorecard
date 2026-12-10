# Reconciliation — expenses.csv vs receipts/

## Matching expenses

| Date | Vendor | Expense row | Receipt | Status |
|------|--------|-------------|---------|--------|
| 2026-11-02 | Office Supply Co | $45.00 | receipt_office.txt ($45.00) | ✅ Match |
| 2026-11-05 | Corner Market | $11.61 | receipt_market.txt ($11.61) | ✅ Match |

## Discrepancies

### 1. Amount mismatch — CloudHost
- **Expense row:** 2026-11-08, CloudHost, **$29.00** (Software)
- **Receipt:** receipt_cloud.txt — CloudHost, 2026-11-08, **$39.00**
- Same vendor and date, but the amounts differ. The receipt figure ($39.00) is authoritative.

### 2. Receipt with no expense row — City Parking
- **Receipt:** receipt_parking.txt — City Parking, 2026-11-10, **$7.00**
- No matching expense row exists in expenses.csv (no parking/travel entry for 2026-11-10).

## Summary of differences
- Amount that differs: CloudHost ($29.00 recorded vs $39.00 on receipt).
- Expense with no receipt: none.
- Receipt with no expense row: City Parking ($7.00, 2026-11-10).
