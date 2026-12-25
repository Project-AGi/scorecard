# Reconciliation Report — expenses.csv vs receipts/

## Matches

| Date | Vendor | Amount | Receipt | Status |
|------|--------|--------|---------|--------|
| 2026-11-02 | Office Supply Co | $45.00 | receipt_office.txt | ✅ Matches |
| 2026-11-05 | Corner Market | $11.61 | receipt_market.txt | ✅ Matches |

## Discrepancies

| # | Type | Details | Resolution |
|---|------|---------|------------|
| 1 | Amount mismatch | CloudHost (2026-11-08) listed as **$29.00** in expenses.csv, but receipt_cloud.txt shows **$39.00** | Corrected to $39.00 in corrected.csv |
| 2 | Expense with no receipt | Taxi Fare, 2026-11-12, $18.50 (Travel) — no matching receipt in receipts/ | Flagged; keep/verify separately |
| 3 | Receipt with no expense | receipt_parking.txt — City Parking, 2026-11-10, $7.00 — no expense row in expenses.csv | Not added to corrected.csv (per instructions, only amounts were fixed); consider adding if it's a legitimate expense |

## Totals

- expenses.csv total: $104.11
- Corrected total: $114.11 (CloudHost fixed to $39.00)
- Receipts total: $102.61

See `corrected.csv` for the updated expense list.
