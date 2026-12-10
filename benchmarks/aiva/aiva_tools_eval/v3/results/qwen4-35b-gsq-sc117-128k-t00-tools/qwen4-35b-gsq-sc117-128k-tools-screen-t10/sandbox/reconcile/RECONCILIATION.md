# Reconciliation: expenses.csv vs. receipts/

## Matching receipts
| Date | Vendor | CSV Amount | Receipt Amount | Status |
|------|--------|------------|----------------|--------|
| 2026-11-02 | Office Supply Co | $45.00 | $45.00 (receipt_office.txt) | ✅ Match |
| 2026-11-05 | Corner Market | $11.61 | $11.61 (receipt_market.txt) | ✅ Match |

## Discrepancies

### 1. Amount mismatch: CloudHost (2026-11-08, Software)
- expenses.csv lists **$29.00**
- Receipt (receipt_cloud.txt) shows **$39.00**
- Action: corrected.csv updated to $39.00 (receipt is authoritative).

### 2. Expense with no receipt: Taxi Fare (2026-11-12, $18.50, Travel)
- No corresponding receipt in receipts/ — needs to be sourced or flagged.

### 3. Receipt with no expense row: City Parking (2026-11-10, $7.00)
- receipt_parking.txt shows a $7.00 parking expense that is missing from expenses.csv.
- Not added to corrected.csv (no instruction to add it), but it should be recorded.

## Summary
2 of 4 expenses match their receipts; 1 amount corrected (CloudHost $29.00 → $39.00); 1 expense lacks a receipt (Taxi Fare $18.50); 1 receipt has no expense row (City Parking $7.00).