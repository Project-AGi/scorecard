# Reconciliation Report

## Matching Expenses

| Date | Vendor | Amount | Status |
|------|--------|--------|--------|
| 2026-11-02 | Office Supply Co | $45.00 | ✅ Matches receipt |
| 2026-11-05 | Corner Market | $11.61 | ✅ Matches receipt |

## Discrepancies

### 1. Amount Mismatch
- **Expense:** CloudHost on 2026-11-08, $29.00 (Software)
- **Receipt:** CloudHost on 2026-11-08, $39.00
- **Difference:** $10.00 (receipt is higher)

### 2. Expense with No Receipt
- **Taxi Fare** on 2026-11-12, $18.50 (Travel)
- No matching receipt found in `receipts/` folder

### 3. Receipt with No Expense Row
- **City Parking** on 2026-11-10, $7.00
- Receipt exists (`receipt_parking.txt`) but no corresponding expense entry
