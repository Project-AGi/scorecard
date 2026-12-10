# Expense Reconciliation Report

## Matching Expenses

| Date | Vendor | Amount | Category | Status |
|------|--------|--------|----------|--------|
| 2026-11-02 | Office Supply Co | $45.00 | Office | ✓ Matched |
| 2026-11-05 | Corner Market | $11.61 | Groceries | ✓ Matched |

## Discrepancies

### Amount Mismatch
| Date | Vendor | Expense Amount | Receipt Amount | Difference |
|------|--------|----------------|----------------|------------|
| 2026-11-08 | CloudHost | $29.00 | $39.00 | +$10.00 |

### Expense Without Receipt
| Date | Vendor | Amount | Category |
|------|--------|--------|----------|
| 2026-11-12 | Taxi Fare | $18.50 | Travel |

### Receipt Without Expense
| Date | Vendor | Amount |
|------|--------|--------|
| 2026-11-10 | City Parking | $7.00 |

## Summary
- Total expenses in CSV: 4
- Total receipts found: 4
- Matched: 2
- Amount mismatch: 1 (CloudHost)
- Missing receipt: 1 (Taxi Fare)
- Unmatched receipt: 1 (City Parking)
