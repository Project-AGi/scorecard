# Reconciliation: expenses.csv vs receipts/

## Matching (4 receipts, 4 expense rows)

| Date | Vendor | Amount (CSV) | Amount (Receipt) | Status |
|------|--------|--------------|------------------|--------|
| 2026-11-02 | Office Supply Co | $45.00 | $45.00 | ✅ Match |
| 2026-11-05 | Corner Market | $11.61 | $11.61 | ✅ Match |
| 2026-11-08 | CloudHost | $29.00 | $39.00 | ❌ Discrepancy |
| 2026-11-12 | Taxi Fare | $18.50 | — | ❌ No receipt |

## Discrepancies

1. **CloudHost — amount differs.** expenses.csv records **$29.00** (Software, 2026-11-08), but the receipt (`receipt_cloud.txt`) shows **$39.00**. The receipt figure is authoritative; corrected.csv uses **$39.00**.
2. **Taxi Fare — no receipt.** The expense row for 2026-11-12 ($18.50, Travel) has no matching receipt in `receipts/`.
3. **Receipt with no expense row.** `receipt_parking.txt` (City Parking, 2026-11-10, $7.00) has no corresponding entry in expenses.csv.
